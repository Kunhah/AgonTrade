#!/usr/bin/env python3
"""
Active-bot capacity test for the EpochalQuant backend.

Background
----------
Each "active bot" in the backend is a HashMap entry inside the trading
engine, not a tokio task. On every kline tick, a single
`websocket_signal_loop` iterates every active bot and runs
`strategy.analyze()`. The first ceiling is therefore CPU * N_active_bots
per tick, with the broadcast::channel(1000) acting as the hard wall —
if processing falls behind, kline signals are silently dropped.

This script doesn't try to *measure* that CPU cost directly; that's what
Netdata / `docker stats` / `docker logs | grep lagged` are for on the
VPS side (see observe_backend.sh). It just creates and activates N bots
so you have something to measure.

What it does
------------
1. Logs in as an admin user, captures JWT.
2. Concurrently creates N bots for `--target-user-id`, all named
   `loadtest_bot_<run-id>_<index>`, all sharing the same symbol +
   timeframe + indicator config so per-bot cost is comparable.
3. Concurrently starts (activates) every created bot.
4. Polls `/api/bots` to confirm activation count.
5. Provides `--mode teardown` to delete every `loadtest_bot_<run-id>_*`
   bot it created — leave nothing behind.

Prerequisites (one-time, manual)
--------------------------------
- A test user upgraded to Enterprise tier in Cassandra (`active_bots`
  cap of 999,999). Pass that UUID via --target-user-id.
- The backend's INTERNAL_SYNC_SECRET (the `x-internal-admin-secret`
  header is what unlocks `target_user_id` in `POST /api/bots`).
- Any valid login credentials for the JWT (does NOT need to be the
  target user — admin override does the rest).

Usage
-----
  # 1. Create + start 100 bots, watch the VPS in another terminal
  python3 loadtest/bot_capacity.py \\
    --base-url https://api.epochalquant.cloud \\
    --admin-email admin@yourdomain.com \\
    --admin-password '...' \\
    --admin-secret "$INTERNAL_SYNC_SECRET" \\
    --target-user-id <enterprise-user-uuid> \\
    --count 100 \\
    --mode sweep

  # 2. Repeat at 500, 1000 — same --run-id reuses the same name prefix
  ... --count 500 ...
  ... --count 1000 ...

  # 3. When done, tear down everything this script created in this run
  ... --mode teardown --run-id <run-id-from-step-1>

Outputs
-------
- Stdout: human-readable progress + timing.
- A JSON summary at the end with per-phase timing and counts.
- Bot IDs are stored in /tmp/eq_loadtest_<run-id>.json so teardown can
  find them across script invocations.
"""

from __future__ import annotations

import argparse
import atexit
import concurrent.futures as cf
import json
import os
import random
import signal
import string
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# --------------------------------------------------------------------------- #
# HTTP helpers (stdlib only — runs anywhere Python 3 runs)                    #
# --------------------------------------------------------------------------- #


@dataclass
class HttpResult:
    status: int
    body: dict
    elapsed_ms: float


def http_request(
    method: str,
    url: str,
    headers: dict[str, str],
    body: Optional[dict] = None,
    timeout: float = 15.0,
) -> HttpResult:
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers = {**headers, "Content-Type": "application/json"}

    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode("utf-8", errors="replace")
            elapsed_ms = (time.perf_counter() - start) * 1000
            try:
                parsed = json.loads(payload) if payload else {}
            except json.JSONDecodeError:
                parsed = {"_raw": payload}
            return HttpResult(resp.status, parsed, elapsed_ms)
    except urllib.error.HTTPError as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        try:
            parsed = json.loads(e.read().decode("utf-8", errors="replace"))
        except Exception:
            parsed = {}
        return HttpResult(e.code, parsed, elapsed_ms)
    except (urllib.error.URLError, TimeoutError) as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return HttpResult(0, {"_error": str(e)}, elapsed_ms)


# --------------------------------------------------------------------------- #
# Test orchestration                                                          #
# --------------------------------------------------------------------------- #


@dataclass
class TestConfig:
    base_url: str
    admin_username: Optional[str]
    admin_password: Optional[str]
    admin_secret: str
    target_user_id: str
    count: int
    run_id: str
    concurrency: int
    symbol: str
    timeframe: str
    broker: str
    state_path: Path
    auto_teardown_after: int = 0   # seconds; 0 disables auto-cleanup
    preauth_jwt: Optional[str] = None   # skip login, use this token directly
    reconcile_wait_s: int = 320   # backend reconcile loop runs every 300s
    configs: int = 0   # >0 enables multi-config mode (overrides --count)
    bots_per_config: int = 10
    config_pairs: list = field(default_factory=list)   # generated (symbol, tf)


# Pool of liquid Binance Spot pairs + common timeframes. Combined
# pairwise to get up to 50 unique (symbol, timeframe) configs in
# multi-config mode. Each unique pair opens its own WS subscription
# on the engine side — that's exactly the load profile we want to
# simulate (many small subscriptions rather than one big one).
SYMBOL_POOL = [
    # Top 30 by volume — gives 30 × 5 tf = 150 unique configs max.
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT", "MATICUSDT",
    "DOTUSDT", "LTCUSDT", "TRXUSDT", "ATOMUSDT", "NEARUSDT",
    "APTUSDT", "UNIUSDT", "ARBUSDT", "OPUSDT", "INJUSDT",
    "FILUSDT", "ICPUSDT", "TIAUSDT", "SUIUSDT", "SEIUSDT",
    "PEPEUSDT", "SHIBUSDT", "BCHUSDT", "ETCUSDT", "RNDRUSDT",
]
TIMEFRAME_POOL = ["1m", "5m", "15m", "1h", "4h"]


def generate_config_pairs(n: int) -> list[tuple[str, str]]:
    """Generate up to n unique (symbol, timeframe) pairs.

    Cycles symbols faster than timeframes so the lowest counts still
    hit multiple symbols (more realistic than 1 symbol × N timeframes).
    """
    pairs = []
    for tf in TIMEFRAME_POOL:
        for sym in SYMBOL_POOL:
            pairs.append((sym, tf))
            if len(pairs) >= n:
                return pairs
    return pairs


# Module-level: signal handlers + atexit need to reach the state from
# anywhere. Kept small on purpose.
_STATE_LOCK = threading.Lock()
_CREATED_IDS: list[str] = []
_INTERRUPTED = threading.Event()
_ACTIVE_CFG: Optional["TestConfig"] = None
_CREATE_ERR_LOGGED = False
_CREATE_PARSE_LOGGED = False


@dataclass
class Phase:
    name: str
    duration_s: float
    ok: int = 0
    fail: int = 0
    notes: list[str] = field(default_factory=list)


def login(cfg: TestConfig) -> str:
    """Return a JWT for the admin/login user.

    The EpochalQuant_Bot backend's POST /api/auth/login takes
    {"username", "password"} (NOT email) and returns
    {"access_token", "refresh_token", ...}.
    """
    print(f"[login] POST {cfg.base_url}/api/auth/login as {cfg.admin_username}")
    res = http_request(
        "POST",
        f"{cfg.base_url}/api/auth/login",
        headers={},
        body={"username": cfg.admin_username, "password": cfg.admin_password},
    )
    if res.status != 200:
        sys.exit(f"login failed: status={res.status} body={res.body}")
    token = res.body.get("access_token")
    if not token:
        sys.exit(f"login succeeded but no access_token in body: keys={list(res.body)}")
    print(f"[login] ok ({res.elapsed_ms:.0f} ms)")
    return token


def admin_headers(cfg: TestConfig, jwt: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {jwt}",
        "x-internal-admin-secret": cfg.admin_secret,
    }


def create_one_bot(cfg: TestConfig, jwt: str, idx: int) -> Optional[str]:
    """Create a single bot. Returns the bot UUID on success, None otherwise.

    In multi-config mode (cfg.configs > 0), bot `idx` is assigned a
    (symbol, timeframe) pair by dividing idx by bots_per_config —
    indices 0..M-1 → config 0, M..2M-1 → config 1, etc. So sequential
    creation produces bots clustered by config, which keeps each
    config's bots contiguous in the state file (easier teardown
    accounting).
    """
    if cfg.config_pairs:
        config_idx = idx // cfg.bots_per_config
        if config_idx >= len(cfg.config_pairs):
            config_idx = config_idx % len(cfg.config_pairs)
        symbol, timeframe = cfg.config_pairs[config_idx]
    else:
        symbol, timeframe = cfg.symbol, cfg.timeframe

    name = f"loadtest_bot_{cfg.run_id}_{idx:05d}"
    payload = {
        "name": name,
        "broker": cfg.broker,
        "symbol": symbol,
        "quantity": "0.001",
        "sensitivity_buy": "0.5",
        "sensitivity_sell": "0.5",
        "threshold": "0.1",
        "timeframe": timeframe,
        "is_minimal": False,
        "simulation_mode": True,
        "target_user_id": cfg.target_user_id,
    }
    res = http_request(
        "POST",
        f"{cfg.base_url}/api/bots",
        headers=admin_headers(cfg, jwt),
        body=payload,
    )
    if res.status not in (200, 201):
        # Print only the first failure so we don't spam thousands of lines.
        global _CREATE_ERR_LOGGED
        if not _CREATE_ERR_LOGGED:
            _CREATE_ERR_LOGGED = True
            print(
                f"[create] first failure: status={res.status} body={res.body!r}",
                file=sys.stderr,
            )
        return None
    # Backend handler returns {"bot_id": "...", "success": true, "message": "..."}.
    # Tolerate the other common shapes too in case the handler evolves.
    bid = (
        res.body.get("bot_id")
        or res.body.get("id")
        or (res.body.get("data") or {}).get("bot_id")
        or (res.body.get("data") or {}).get("id")
    )
    if not bid:
        global _CREATE_PARSE_LOGGED
        if not _CREATE_PARSE_LOGGED:
            _CREATE_PARSE_LOGGED = True
            print(
                f"[create] couldn't find bot_id in 200 response: body={res.body!r}",
                file=sys.stderr,
            )
    return bid


def start_one_bot(cfg: TestConfig, jwt: str, bot_id: str) -> bool:
    res = http_request(
        "POST",
        f"{cfg.base_url}/api/bots/{bot_id}/start",
        headers=admin_headers(cfg, jwt),
    )
    if res.status != 200:
        return False
    body = res.body
    # The handler returns 200 with {"success": false} when the tier cap
    # is exceeded — treat that as a failure.
    if isinstance(body, dict) and body.get("success") is False:
        return False
    return True


def delete_one_bot(cfg: TestConfig, jwt: str, bot_id: str) -> bool:
    res = http_request(
        "DELETE",
        f"{cfg.base_url}/api/bots/{bot_id}",
        headers=admin_headers(cfg, jwt),
    )
    return res.status in (200, 204, 404)


def list_bots_for_user(cfg: TestConfig, jwt: str) -> list[dict]:
    """Best-effort listing. Adjust the query param if your handler differs."""
    res = http_request(
        "GET",
        f"{cfg.base_url}/api/bots?user_id={cfg.target_user_id}",
        headers=admin_headers(cfg, jwt),
    )
    if res.status != 200:
        return []
    body = res.body
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        return body.get("bots") or body.get("data") or []
    return []


# --------------------------------------------------------------------------- #
# Modes                                                                       #
# --------------------------------------------------------------------------- #


def run_phase_in_parallel(
    name: str,
    work_items: list,
    fn,
    concurrency: int,
) -> Phase:
    phase = Phase(name=name, duration_s=0)
    start = time.perf_counter()
    with cf.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = [ex.submit(fn, item) for item in work_items]
        for f in cf.as_completed(futures):
            try:
                if f.result():
                    phase.ok += 1
                else:
                    phase.fail += 1
            except Exception as e:
                phase.fail += 1
                phase.notes.append(repr(e))
    phase.duration_s = time.perf_counter() - start
    return phase


def save_state(cfg: TestConfig, bot_ids: list[str]) -> None:
    """Atomic-ish: write to .tmp, rename. Safe under signal interruption."""
    tmp = cfg.state_path.with_suffix(cfg.state_path.suffix + ".tmp")
    tmp.write_text(json.dumps({"run_id": cfg.run_id, "bot_ids": bot_ids}, indent=2))
    tmp.replace(cfg.state_path)


def load_state(cfg: TestConfig) -> list[str]:
    if not cfg.state_path.exists():
        return []
    return json.loads(cfg.state_path.read_text()).get("bot_ids", [])


def _persist_current_state() -> None:
    """atexit / signal-handler entrypoint. Writes whatever we have so far."""
    if _ACTIVE_CFG is None:
        return
    with _STATE_LOCK:
        if _CREATED_IDS:
            try:
                save_state(_ACTIVE_CFG, list(_CREATED_IDS))
            except Exception as e:
                # We're shutting down — log and move on.
                print(f"[atexit] failed to persist state: {e!r}", file=sys.stderr)


def _signal_handler(signum, _frame) -> None:
    """Mark interrupted; let the main loop notice and run teardown."""
    _INTERRUPTED.set()
    print(
        f"\n[signal] received {signal.Signals(signum).name} — "
        f"will cleanup before exit",
        file=sys.stderr,
    )


def _install_safety_net(cfg: TestConfig) -> None:
    global _ACTIVE_CFG
    _ACTIVE_CFG = cfg
    atexit.register(_persist_current_state)
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)


def _interruptible_sleep(seconds: int, label: str) -> bool:
    """Sleep in 5s slices so Ctrl-C exits promptly. Returns True if interrupted."""
    print(f"[{label}] sleeping {seconds}s (Ctrl-C aborts and runs teardown)")
    remaining = seconds
    while remaining > 0:
        if _INTERRUPTED.is_set():
            return True
        chunk = min(5, remaining)
        time.sleep(chunk)
        remaining -= chunk
        if remaining > 0 and remaining % 60 == 0:
            print(f"[{label}] {remaining}s remaining")
    return False


def mode_sweep(cfg: TestConfig) -> None:
    _install_safety_net(cfg)
    if cfg.preauth_jwt:
        print(f"[auth] using pre-supplied JWT (skipping login)")
        jwt = cfg.preauth_jwt
    else:
        jwt = login(cfg)
    overall_start = time.perf_counter()

    # 1. Create
    print(f"\n[create] creating {cfg.count} bots (concurrency={cfg.concurrency})")

    # Resume from prior state (e.g. earlier run with same --run-id).
    existing = load_state(cfg)
    if existing:
        print(f"[create] resuming from prior state ({len(existing)} bots in state file)")
        with _STATE_LOCK:
            _CREATED_IDS.extend(existing)

    save_every = 25  # incremental persist so interrupts never lose ids

    def _create(i):
        if _INTERRUPTED.is_set():
            return False
        bid = create_one_bot(cfg, jwt, i)
        if not bid:
            return False
        with _STATE_LOCK:
            _CREATED_IDS.append(bid)
            if len(_CREATED_IDS) % save_every == 0:
                save_state(cfg, list(_CREATED_IDS))
        return True

    new_indices = list(range(len(existing), len(existing) + cfg.count))
    create_phase = run_phase_in_parallel("create", new_indices, _create, cfg.concurrency)
    save_state(cfg, list(_CREATED_IDS))  # final persist
    print(
        f"[create] done: ok={create_phase.ok} fail={create_phase.fail} "
        f"in {create_phase.duration_s:.1f}s "
        f"({create_phase.ok / max(create_phase.duration_s, 0.01):.1f}/s)"
    )

    if _INTERRUPTED.is_set():
        print("[create] interrupted — skipping start phase, running teardown")
        mode_teardown(cfg)
        return

    if create_phase.ok == 0:
        sys.exit("[create] zero bots created — aborting (check admin secret + target user)")

    # Re-bind for the rest of the function (the original code used a local
    # named created_ids).
    created_ids = list(_CREATED_IDS)

    # 2. Start
    print(f"\n[start] activating {len(created_ids)} bots")

    def _start(bid):
        if _INTERRUPTED.is_set():
            return False
        return start_one_bot(cfg, jwt, bid)

    start_phase = run_phase_in_parallel("start", created_ids, _start, cfg.concurrency)
    print(
        f"[start] done: ok={start_phase.ok} fail={start_phase.fail} "
        f"in {start_phase.duration_s:.1f}s"
    )
    if start_phase.fail > 0:
        print(
            f"[start] ⚠ {start_phase.fail} failed to start — "
            f"likely the target user's tier cap is exhausted "
            f"(check that target user is Enterprise tier)"
        )

    if _INTERRUPTED.is_set():
        print("[start] interrupted — running teardown")
        mode_teardown(cfg)
        return

    # 3. Wait for reconcile
    reconcile_wait = cfg.reconcile_wait_s
    print(
        f"\n[reconcile] waiting {reconcile_wait}s for the backend's reconcile loop "
        f"to pick these bots up into its in-memory active_bots map"
    )
    for sec in range(0, reconcile_wait, 30):
        if _INTERRUPTED.is_set():
            break
        time.sleep(min(30, reconcile_wait - sec))
        listed = list_bots_for_user(cfg, jwt)
        active = sum(1 for b in listed if b.get("is_active"))
        print(f"[reconcile] t={sec + 30}s  user has {active} active bots in API view")

    if _INTERRUPTED.is_set():
        print("[reconcile] interrupted — running teardown")
        mode_teardown(cfg)
        return

    # 4. Optional observation window + auto teardown.
    if cfg.auto_teardown_after > 0:
        print(
            f"\n[observe] holding for {cfg.auto_teardown_after}s so you can "
            f"watch backend CPU / `lagged on broadcast` warnings on the VPS"
        )
        _interruptible_sleep(cfg.auto_teardown_after, "observe")
        print("\n[auto-teardown] cleanup window done — deleting bots now")
        mode_teardown(cfg)
        return

    summary = {
        "run_id": cfg.run_id,
        "count_requested": cfg.count,
        "created_ok": create_phase.ok,
        "created_fail": create_phase.fail,
        "started_ok": start_phase.ok,
        "started_fail": start_phase.fail,
        "create_duration_s": round(create_phase.duration_s, 2),
        "start_duration_s": round(start_phase.duration_s, 2),
        "total_duration_s": round(time.perf_counter() - overall_start, 2),
        "state_file": str(cfg.state_path),
        "next_step": (
            "On the VPS, watch backend container CPU + `docker logs backend-blue "
            "2>&1 | grep -i 'lagged on broadcast'` for at least one full kline "
            "tick (60s on a 1m timeframe). If you see lag warnings, you've found "
            "the ceiling for this strategy config."
        ),
    }
    print("\n[summary]")
    print(json.dumps(summary, indent=2))


def mode_teardown(cfg: TestConfig) -> None:
    jwt = cfg.preauth_jwt if cfg.preauth_jwt else login(cfg)
    ids = load_state(cfg)
    if not ids:
        print(f"[teardown] no state file at {cfg.state_path} — nothing to delete")
        return
    print(f"[teardown] deleting {len(ids)} bots from run {cfg.run_id}")
    phase = run_phase_in_parallel(
        "delete",
        ids,
        lambda bid: delete_one_bot(cfg, jwt, bid),
        cfg.concurrency,
    )
    print(
        f"[teardown] done: ok={phase.ok} fail={phase.fail} "
        f"in {phase.duration_s:.1f}s"
    )
    if phase.ok == len(ids):
        cfg.state_path.unlink(missing_ok=True)
        print(f"[teardown] state file removed")


# --------------------------------------------------------------------------- #
# CLI                                                                         #
# --------------------------------------------------------------------------- #


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-url", required=True, help="e.g. http://localhost:5000 (via SSH tunnel) or https://api.epochalquant.cloud")
    p.add_argument("--admin-username", required=False, help="username field, not email — required unless --jwt is used")
    p.add_argument("--admin-password", required=False, help="required unless --jwt is used")
    p.add_argument("--jwt", required=False, help="skip login: use this access_token directly (e.g. obtained from frontend /api/auth/login)")
    p.add_argument("--admin-secret", required=True, help="value of INTERNAL_SYNC_SECRET")
    p.add_argument("--target-user-id", required=True, help="UUID of Enterprise-tier test user")
    p.add_argument(
        "--count",
        type=int,
        default=100,
        help="total bots to create. Ignored if --configs is set (uses configs * bots-per-config instead).",
    )
    p.add_argument(
        "--configs",
        type=int,
        default=0,
        metavar="N",
        help=(
            "multi-config mode: create N unique (symbol, timeframe) pairs, "
            "each opening its own Binance WS subscription. e.g. --configs 50 "
            "--bots-per-config 10 creates 500 bots across 50 WS subscriptions. "
            "Symbol pool is the top 20 USDT pairs; timeframes are 1m,5m,15m,1h,4h."
        ),
    )
    p.add_argument(
        "--bots-per-config",
        type=int,
        default=10,
        metavar="M",
        help="bots to create for each (symbol, timeframe) config. Only used with --configs.",
    )
    p.add_argument(
        "--mode",
        choices=("sweep", "teardown"),
        default="sweep",
        help="sweep = create+start+observe; teardown = delete bots from --run-id",
    )
    p.add_argument(
        "--run-id",
        default="".join(random.choices(string.ascii_lowercase + string.digits, k=6)),
        help="opaque tag used to name bots and locate the state file (default: random)",
    )
    p.add_argument(
        "--concurrency",
        type=int,
        default=20,
        help="parallel in-flight requests during create/start/delete",
    )
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--timeframe", default="1m")
    p.add_argument(
        "--broker",
        default="binance_spot",
        help=(
            "broker identifier the engine recognizes — accepted values include "
            "binance_spot, binance_futures, kucoin, coinbase, kraken, "
            "kraken_futures, mexc, okx, coinex, coinw, pancakeswap, sushiswap, "
            "onchain. plain 'binance' is NOT valid and the engine will reject "
            "every kline tick with 'Unsupported broker'."
        ),
    )
    p.add_argument(
        "--state-dir",
        default="/tmp",
        help="where to write the run state file (default: /tmp)",
    )
    p.add_argument(
        "--reconcile-wait",
        type=int,
        default=320,
        metavar="SECONDS",
        help=(
            "how long to wait between activating bots and observing them. "
            "the backend's reconcile loop ticks every 300s, so the in-memory "
            "active_bots map won't pick up new activations until that. for "
            "a smoke test, set this to 0 — the test will verify create+start "
            "without waiting for the engine to pick them up."
        ),
    )
    p.add_argument(
        "--auto-teardown-after",
        type=int,
        default=0,
        metavar="SECONDS",
        help=(
            "after the reconcile wait, hold for this many seconds and then "
            "automatically delete every bot the run created. 0 (default) "
            "leaves bots in place — you'll need --mode teardown later. "
            "Ctrl-C during the hold also triggers immediate teardown."
        ),
    )
    args = p.parse_args()

    if not args.jwt and (not args.admin_username or not args.admin_password):
        sys.exit("must provide either --jwt or both --admin-username and --admin-password")

    config_pairs = []
    effective_count = args.count
    if args.configs > 0:
        config_pairs = generate_config_pairs(args.configs)
        if len(config_pairs) < args.configs:
            print(
                f"[init] WARN requested {args.configs} configs but pool has only "
                f"{len(SYMBOL_POOL) * len(TIMEFRAME_POOL)} unique pairs — using {len(config_pairs)}",
                file=sys.stderr,
            )
        effective_count = len(config_pairs) * args.bots_per_config
        print(
            f"[init] multi-config mode: {len(config_pairs)} configs × "
            f"{args.bots_per_config} bots = {effective_count} total bots, "
            f"{len(config_pairs)} distinct WS subscriptions"
        )

    cfg = TestConfig(
        base_url=args.base_url.rstrip("/"),
        admin_username=args.admin_username,
        admin_password=args.admin_password,
        admin_secret=args.admin_secret,
        target_user_id=args.target_user_id,
        count=effective_count,
        run_id=args.run_id,
        concurrency=args.concurrency,
        symbol=args.symbol,
        timeframe=args.timeframe,
        broker=args.broker,
        state_path=Path(args.state_dir) / f"eq_loadtest_{args.run_id}.json",
        auto_teardown_after=args.auto_teardown_after,
        preauth_jwt=args.jwt,
        reconcile_wait_s=args.reconcile_wait,
        configs=args.configs,
        bots_per_config=args.bots_per_config,
        config_pairs=config_pairs,
    )

    print(f"=== EpochalQuant bot-capacity test  run_id={cfg.run_id}  mode={args.mode} ===")
    print(f"target: {cfg.base_url}  target_user_id: {cfg.target_user_id}")

    if args.mode == "sweep":
        mode_sweep(cfg)
    elif args.mode == "teardown":
        mode_teardown(cfg)


if __name__ == "__main__":
    main()
