#!/usr/bin/env python3
"""Verify that every asset the shipped web bundle references is actually servable.

Why this exists
---------------
On 2026-07-23 a frontend image shipped in which the JS glue statically imported four
files that were not in the image:

    import { RawInterpreter }   from './snippets/dioxus-interpreter-js-<h>/inline0.js';
    import { setAttributeInner } from './snippets/dioxus-interpreter-js-<h>/src/js/set_attribute.js';
    import { get_select_data }   from './snippets/dioxus-web-<h>/inline0.js';
    import { WebDioxusChannel }  from './snippets/dioxus-web-<h>/src/js/eval.js';

plus a `./__wasm_split.js` that the wasm imported but that was never generated. A failed
static ESM import aborts evaluation of the whole module, so the wasm never instantiated,
the client root stayed empty, and the SSR shell rendered as a dead page. Every existing
gate passed: the smoke test only checked the backend binary, and the one JS/WASM check was
explicitly skipped for that build mode.

The check
---------
Walk the real reference graph of the built image, exactly as a browser would:

  HTML root -> <script src> / <link href> -> JS -> `import ... from "..."` -> JS -> ...

resolving every specifier against *the URL of the file that referenced it* (this is the
step that catches the outage: './snippets/x.js' referenced from '/assets/glue.js' resolves
to '/assets/snippets/x.js', not '/snippets/x.js'), then map each resolved URL through the
backend's actual static route table and assert the target exists.

Design rule this file exists to enforce
---------------------------------------
A build mode must NEVER select which correctness checks apply. This script does not ask
"which mode did the operator request, so what should I skip?" -- it asks the artifact what
it references and verifies every reference resolves. `--expect-mode` only adds an
additional assertion (did you get the shape you asked for); it never subtracts one.

Stdlib only, runs on the publish host. The runtime image is debian-slim with no python3.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

# Extensions whose failure is fatal to app boot. A missing one of these served as the SPA
# HTML fallback is a MIME failure, which kills module evaluation exactly like a 404 does.
FATAL_EXTS = {".js", ".mjs", ".wasm", ".css", ".json"}
# Followed recursively for further references.
SCRIPT_EXTS = {".js", ".mjs"}
# Missing ones of these degrade the page but do not stop the app booting.
WARN_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".woff", ".woff2", ".ttf"}

LINK_RELS_FATAL = {"modulepreload", "preload", "stylesheet", "manifest"}
LINK_RELS_WARN = {"icon", "shortcut icon", "apple-touch-icon", "mask-icon"}


# --------------------------------------------------------------------------------------
# Findings
# --------------------------------------------------------------------------------------

class Finding:
    __slots__ = ("verdict", "url", "referrer", "spec", "detail")

    def __init__(self, verdict, url, referrer, spec, detail=""):
        self.verdict = verdict
        self.url = url
        self.referrer = referrer
        self.spec = spec
        self.detail = detail

    def is_fatal(self):
        return self.verdict in ("MISSING_STRICT", "SPA_SHADOWED", "NO_ROUTE", "INVARIANT", "WASM_IMPORT")

    def __str__(self):
        base = f"{self.verdict:<14} {self.url}"
        if self.referrer:
            base += f"\n{'':<14}   <- referenced by {self.referrer}"
        if self.spec:
            base += f" as {self.spec!r}"
        if self.detail:
            base += f"\n{'':<14}   {self.detail}"
        return base


# --------------------------------------------------------------------------------------
# JS source scanning
# --------------------------------------------------------------------------------------

def strip_js_noise(src: str) -> str:
    """Blank out comments while preserving byte offsets and string literals.

    Tracks string literals (' " `) and regex literals so that a quote inside a comment, or
    a '/' inside a string, cannot desynchronise the scanner. Comment bytes become spaces,
    so regex matches below never fire on commented-out code but all offsets still line up.

    The regex-literal heuristic is the standard one: a '/' starts a regex unless the last
    significant token could end an expression (identifier, number, ')', ']', '}').
    """
    out = list(src)
    i, n = 0, len(src)
    prev_significant = ""
    while i < n:
        c = src[i]

        # Line comment
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] not in "\r\n":
                out[i] = " "
                i += 1
            continue

        # Block comment
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            end = n if end == -1 else end + 2
            for j in range(i, end):
                if src[j] not in "\r\n":
                    out[j] = " "
            i = end
            continue

        # String literal — skip over it untouched (contents must survive for extraction).
        if c in "'\"`":
            quote = c
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == quote:
                    i += 1
                    break
                # Template literal ${...} can nest quotes; step through conservatively.
                i += 1
            prev_significant = "str"
            continue

        # Regex literal
        if c == "/" and prev_significant not in ("ident", ")", "]", "}", "str", "num"):
            i += 1
            in_class = False
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == "[":
                    in_class = True
                elif src[i] == "]":
                    in_class = False
                elif src[i] == "/" and not in_class:
                    i += 1
                    break
                elif src[i] in "\r\n":
                    break
                i += 1
            prev_significant = "regex"
            continue

        if c.isalnum() or c in "_$":
            prev_significant = "num" if c.isdigit() else "ident"
        elif c in ")]}":
            prev_significant = c
        elif not c.isspace():
            prev_significant = c
        i += 1

    return "".join(out)


# Named groups, not numbered: this fragment is embedded into several patterns and a
# numeric backreference would shift with each pattern's own groups.
_Q = r"""(?P<q>['"])(?P<spec>[^'"\n]*?)(?P=q)"""
JS_REF_PATTERNS = [
    # import defaultExport, { named } from "spec"   /   export { x } from "spec"
    re.compile(r"""\b(?:import|export)\b[\s\S]{0,400}?\bfrom\s*""" + _Q),
    # bare side-effect import: import "spec"
    re.compile(r"""\bimport\s*""" + _Q),
    # dynamic import with a literal argument: import("spec")
    re.compile(r"""\bimport\s*\(\s*""" + _Q),
    # new URL("spec", import.meta.url)
    re.compile(r"""\bnew\s+URL\s*\(\s*""" + _Q + r"""\s*,\s*import\s*\.\s*meta\s*\.\s*url"""),
]


def extract_js_refs(src: str):
    """Return the set of module specifiers this JS source references statically."""
    clean = strip_js_noise(src)
    specs = set()
    for pat in JS_REF_PATTERNS:
        for m in pat.finditer(clean):
            spec = m.group("spec")
            if spec:
                specs.add(spec)
    return specs


def js_string_literals(src: str):
    """Every string literal in the source — used for the wasm imports-object check."""
    clean = strip_js_noise(src)
    return set(re.findall(r"""['"]([^'"\n]{1,200})['"]""", clean))


# --------------------------------------------------------------------------------------
# HTML scanning
# --------------------------------------------------------------------------------------

class RefParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fatal = []   # specifiers that must resolve
        self.warn = []    # nice-to-have (images, icons)
        self.inline_modules = []
        self._in_module_script = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "script":
            src = a.get("src")
            if src:
                self.fatal.append(src)
            elif a.get("type", "").lower() == "module":
                self._in_module_script = True
        elif tag == "link":
            rel = a.get("rel", "").lower().strip()
            href = a.get("href")
            if not href:
                return
            if rel in LINK_RELS_FATAL:
                self.fatal.append(href)
            elif rel in LINK_RELS_WARN:
                self.warn.append(href)
        elif tag == "img":
            if a.get("src"):
                self.warn.append(a["src"])
        elif tag == "source":
            if a.get("src"):
                self.warn.append(a["src"])

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_module_script = False

    def handle_data(self, data):
        # An inline <script type="module"> can carry static imports too.
        if self._in_module_script and data.strip():
            self.inline_modules.append(data)


# --------------------------------------------------------------------------------------
# WASM import section
# --------------------------------------------------------------------------------------

def _leb128(buf, pos):
    result = 0
    shift = 0
    while True:
        if pos >= len(buf):
            raise ValueError("truncated LEB128")
        byte = buf[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return result, pos
        shift += 7
        if shift > 35:
            raise ValueError("LEB128 too long")


def wasm_import_modules(data: bytes):
    """Return the set of import *module* names declared by a wasm binary.

    Under `wasm-bindgen --target web` most of these are satisfied from the JS glue's
    imports object and never fetched (e.g. './agontrade_frontend_bg.js', which does not
    exist on disk and legitimately never will). But a module name the glue neither provides
    nor imports is unsatisfiable at instantiation time -- that is exactly what
    './__wasm_split.js' was.
    """
    if data[:4] != b"\x00asm":
        raise ValueError("not a wasm module")
    pos = 8  # magic + version
    modules = set()
    while pos < len(data):
        section_id = data[pos]
        pos += 1
        size, pos = _leb128(data, pos)
        end = pos + size
        if section_id == 2:  # import section
            count, p = _leb128(data, pos)
            for _ in range(count):
                mlen, p = _leb128(data, p)
                module = data[p:p + mlen].decode("utf-8", "replace")
                p += mlen
                flen, p = _leb128(data, p)
                p += flen  # field name
                kind = data[p]
                p += 1
                if kind == 0x00:      # func: typeidx
                    _, p = _leb128(data, p)
                elif kind == 0x01:    # table: elemtype + limits
                    p += 1
                    flags, p = _leb128(data, p)
                    _, p = _leb128(data, p)
                    if flags & 0x01:
                        _, p = _leb128(data, p)
                elif kind == 0x02:    # memory: limits
                    flags, p = _leb128(data, p)
                    _, p = _leb128(data, p)
                    if flags & 0x01:
                        _, p = _leb128(data, p)
                elif kind == 0x03:    # global: valtype + mut
                    p += 2
                else:
                    raise ValueError(f"unknown import kind {kind}")
                modules.add(module)
            return modules
        pos = end
    return modules


# --------------------------------------------------------------------------------------
# Route table
# --------------------------------------------------------------------------------------

class RouteTable:
    def __init__(self, cfg):
        self.exact = cfg["exact"]
        # Longest prefix first so /assets/ can't be shadowed by a shorter entry.
        self.prefixes = sorted(cfg["prefixes"], key=lambda p: -len(p["url"]))
        self.root = cfg["root"]
        self.never_static = cfg.get("never_static", [])

    def resolve(self, url):
        """Map a site-absolute URL path to (repo_relative_path, strict) or (None, None)."""
        for bad in self.never_static:
            if url.startswith(bad):
                return None, None
        if url in self.exact:
            e = self.exact[url]
            return e["file"], e["strict"]
        for p in self.prefixes:
            if url.startswith(p["url"]):
                return p["dir"] + url[len(p["url"]):], p["strict"]
        rel = url.lstrip("/")
        if url.endswith("/") or rel == "":
            rel = rel + "index.html"
        return rel, self.root["strict"]


def check_route_table_freshness(backend_src: Path, table_cfg):
    """Fail if the backend declares a static prefix this table does not know about."""
    if not backend_src or not backend_src.exists():
        return []
    text = backend_src.read_text(encoding="utf-8", errors="replace")
    declared = {p["url"].rstrip("/") for p in table_cfg["prefixes"]}
    declared |= {u.rstrip("/") for u in table_cfg["exact"]}
    findings = []
    for m in re.finditer(r'nest_service\(\s*"(/[^"]*)"', text):
        prefix = m.group(1).rstrip("/")
        if not prefix or prefix in declared:
            continue
        # Only static-file nests matter; API nests are covered by never_static.
        if any(prefix.startswith(b.rstrip("/")) for b in table_cfg.get("never_static", [])):
            continue
        seg = text[m.start():m.start() + 400]
        if "ServeDir" in seg or "ServeFile" in seg:
            findings.append(Finding(
                "INVARIANT", prefix, str(backend_src), "",
                "backend nests this static prefix but scripts/web_routes.json does not declare it; "
                "the asset-graph gate would mis-resolve URLs under it. Add it to web_routes.json."))
    return findings


# --------------------------------------------------------------------------------------
# Graph walk
# --------------------------------------------------------------------------------------

def html_path_to_url(rel_path: str) -> str:
    parts = rel_path.split("/")
    if parts[-1] == "index.html":
        prefix = "/".join(parts[:-1])
        return "/" + prefix + "/" if prefix else "/"
    return "/" + rel_path


def normalise(url: str) -> str:
    s = urlsplit(url)
    if s.scheme or s.netloc:
        return ""  # external, not our problem
    return unquote(s.path)


def ext_of(url: str) -> str:
    tail = url.rsplit("/", 1)[-1]
    return ("." + tail.rsplit(".", 1)[-1].lower()) if "." in tail else ""


class Verifier:
    def __init__(self, tree: Path, inventory: set, table: RouteTable):
        self.tree = tree
        self.inventory = inventory
        self.table = table
        self.findings = []
        self.visited_urls = set()
        self.visited_js = set()
        self.visited_wasm = set()
        self.ref_count = 0

    def _record(self, verdict, url, referrer, spec, detail=""):
        self.findings.append(Finding(verdict, url, referrer, spec, detail))

    def check_url(self, url, referrer, spec, fatal=True):
        """Resolve one reference; return the repo-relative path if it exists, else None."""
        self.ref_count += 1
        rel, strict = self.table.resolve(url)
        if rel is None:
            self._record("NO_ROUTE", url, referrer, spec,
                         "resolves onto a non-static route (API/ws); it can never be served as a file")
            return None
        if rel in self.inventory:
            return rel

        ext = ext_of(url)
        if strict:
            self._record("MISSING_STRICT", url, referrer, spec,
                         f"expected /web-dist/{rel} -- nested ServeDir has no fallback, so this is a hard 404")
        elif ext in FATAL_EXTS:
            self._record("SPA_SHADOWED", url, referrer, spec,
                         f"expected /web-dist/{rel}; the root ServeDir falls back to index.html, so this "
                         f"returns 200 text/html and fails as a MIME error rather than a 404")
        elif fatal and ext not in WARN_EXTS:
            self._record("MISSING_STRICT", url, referrer, spec, f"expected /web-dist/{rel}")
        else:
            self._record("MISSING_ASSET", url, referrer, spec,
                         f"expected /web-dist/{rel} (non-blocking: degrades the page, does not stop boot)")
        return None

    def walk_js(self, url, rel):
        if url in self.visited_js:
            return
        self.visited_js.add(url)
        path = self.tree / rel
        if not path.exists():
            return  # in the inventory but not extracted for parsing; existence already proven
        src = path.read_text(encoding="utf-8", errors="replace")
        for spec in sorted(extract_js_refs(src)):
            target = normalise(urljoin(url, spec))
            if not target:
                continue
            found = self.check_url(target, url, spec)
            if found and ext_of(target) in SCRIPT_EXTS:
                self.walk_js(target, found)
            elif found and ext_of(target) == ".wasm":
                self.visited_wasm.add((target, found))

    def walk_html(self, rel):
        url = html_path_to_url(rel)
        parser = RefParser()
        parser.feed((self.tree / rel).read_text(encoding="utf-8", errors="replace"))

        specs = [(s, True) for s in parser.fatal] + [(s, False) for s in parser.warn]
        for body in parser.inline_modules:
            specs += [(s, True) for s in extract_js_refs(body)]

        for spec, fatal in specs:
            target = normalise(urljoin(url, spec))
            if not target:
                continue
            found = self.check_url(target, url, spec, fatal=fatal)
            if found and ext_of(target) in SCRIPT_EXTS:
                self.walk_js(target, found)
            elif found and ext_of(target) == ".wasm":
                self.visited_wasm.add((target, found))

    def check_wasm_imports(self):
        """Every wasm import module must be either glue-provided or a resolvable URL."""
        glue_strings = set()
        glue_specs = set()
        for url in self.visited_js:
            rel, _ = self.table.resolve(url)
            p = self.tree / rel if rel else None
            if p and p.exists():
                src = p.read_text(encoding="utf-8", errors="replace")
                glue_strings |= js_string_literals(src)
                glue_specs |= extract_js_refs(src)

        for wasm_url, wasm_rel in sorted(self.visited_wasm):
            path = self.tree / wasm_rel
            if not path.exists():
                continue
            try:
                modules = wasm_import_modules(path.read_bytes())
            except Exception as exc:
                self._record("INVARIANT", wasm_url, "", "", f"could not parse wasm import section: {exc}")
                continue
            for module in sorted(modules):
                if module in glue_specs:
                    continue  # a real static import; already checked as a URL by the graph walk
                if module in glue_strings:
                    continue  # satisfied from the glue's imports object, never fetched
                self._record(
                    "WASM_IMPORT", module, wasm_url, "",
                    "the wasm imports this module but no reachable JS glue either provides it as an "
                    "imports-object key or imports it as a URL, so instantiation cannot succeed. "
                    "(This is the './__wasm_split.js' signature: the cargo feature 'wasm-split' was "
                    "enabled without dx's '--wasm-split' CLI flag, so the splitter never emitted it.)")


# --------------------------------------------------------------------------------------
# Mode invariants
# --------------------------------------------------------------------------------------

def glob_hits(inventory, pattern):
    return [p for p in inventory if fnmatch.fnmatch(p, pattern)]


def detect_mode(inventory):
    has_dx = bool(glob_hits(inventory, "assets/agontrade_frontend-*.js"))
    has_mono = "agontrade_frontend.js" in inventory
    if has_dx and has_mono:
        return "ambiguous"
    if has_dx:
        return "dx"
    if has_mono:
        return "wasmpack"
    return "unknown"


def check_mode_invariants(mode, expect_mode, inventory, tree, table_cfg, verifier):
    findings = []

    if mode in ("unknown", "ambiguous"):
        findings.append(Finding(
            "INVARIANT", f"build-mode={mode}", "", "",
            "cannot identify the build shape from the image contents. Failing closed: an "
            "unrecognised bundle shape is exactly the state that shipped the 07-23 outage."))
        return findings

    if expect_mode and expect_mode != mode:
        findings.append(Finding(
            "INVARIANT", f"build-mode={mode}", "", "",
            f"the build requested {expect_mode!r} but the image contains a {mode!r} bundle"))

    inv = table_cfg.get("mode_invariants", {}).get(mode, {})

    for f in inv.get("require_files", []):
        if f not in inventory:
            findings.append(Finding("INVARIANT", f"/{f}", "", "",
                                    f"required by the {mode} build shape but absent from the image"))
    for g in inv.get("require_globs", []):
        if not glob_hits(inventory, g):
            findings.append(Finding("INVARIANT", g, "", "",
                                    f"no file matches this glob, required by the {mode} build shape"))
    for g in inv.get("forbid_globs", []):
        hits = glob_hits(inventory, g)
        if hits:
            findings.append(Finding(
                "INVARIANT", g, "", "",
                f"{len(hits)} file(s) of the *other* build shape are present (e.g. {hits[0]}). "
                f"Stale artifacts flip the SSG's boot-mode detection -- the 07-23 mechanism. "
                f"Clean web-dist/ and rebuild."))

    html_files = [p for p in inventory if p.endswith(".html")]
    for needle in inv.get("forbid_html_contains", []):
        for rel in html_files:
            p = tree / rel
            if p.exists() and needle in p.read_text(encoding="utf-8", errors="replace"):
                findings.append(Finding(
                    "INVARIANT", f"/{rel}", "", "",
                    f"contains {needle!r}, which must not appear in a {mode} build"))
                break
    # The marker matters only where bootstrap.js runs: it is what bootstrap.js reads to pick
    # its launch path. Standalone pages that never load the app (e.g. the self-contained
    # /static/downloads/*.html tools, one inline <script>) cannot double-launch, so they are
    # exempt; every page that loads bootstrap.js is still checked.
    def _loads_app(rel):
        p = tree / rel
        return p.exists() and "/static/bootstrap" in p.read_text(encoding="utf-8", errors="replace")
    app_html_files = [rel for rel in html_files if _loads_app(rel)]
    for needle in inv.get("require_html_contains", []):
        missing = [rel for rel in app_html_files
                   if needle not in (tree / rel).read_text(encoding="utf-8", errors="replace")]
        if missing:
            findings.append(Finding(
                "INVARIANT", needle, "", "",
                f"{len(missing)} HTML file(s) lack this marker, e.g. /{missing[0]}. In a split build "
                f"every page must carry it, or bootstrap.js falls back to the monolith path and "
                f"double-launches the app."))

    # Head/body pairing: eq-boot-mode meta and the dx glue script must co-occur per page.
    # render_root_redirect() historically emitted the script without the meta.
    if inv.get("require_boot_mode_pairing"):
        for rel in html_files:
            p = tree / rel
            if not p.exists():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            has_meta = "eq-boot-mode" in text
            has_script = re.search(r'<script[^>]+type="module"[^>]+src="/assets/', text) is not None
            if has_meta != has_script:
                findings.append(Finding(
                    "INVARIANT", f"/{rel}", "", "",
                    f"eq-boot-mode meta={has_meta} but dx glue script={has_script}. They must agree "
                    f"per page; a mismatch makes bootstrap.js and the dx glue both try to launch."))

    bindgen = inv.get("bindgen_funcref_check")
    if bindgen:
        js_p, wasm_p = tree / bindgen["js"], tree / bindgen["wasm"]
        if js_p.exists() and wasm_p.exists():
            js_src = js_p.read_text(encoding="utf-8", errors="replace")
            refs = re.findall(r"__wasm_bindgen_func_elem_(\d+)", js_src)
            if refs:
                top = max(refs, key=lambda s: int(s))
                needle = f"__wasm_bindgen_func_elem_{top}".encode()
                if needle not in wasm_p.read_bytes():
                    findings.append(Finding(
                        "INVARIANT", bindgen["js"], "", "",
                        f"JS references {needle.decode()} but the WASM does not export it -- wasm-pack "
                        f"and the wasm-bindgen crate version diverged in this build. Hydration would "
                        f"die with 'is not a function'."))

    # The glue must actually be reachable from the page graph, not merely present on disk.
    if mode == "wasmpack" and "/agontrade_frontend.js" not in verifier.visited_js:
        findings.append(Finding(
            "INVARIANT", "/agontrade_frontend.js", "", "",
            "the monolith glue exists but no HTML page references it (directly or via a "
            "modulepreload hint), so nothing would ever load it"))

    return findings


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True, type=Path,
                    help="directory holding the extracted HTML/JS/WASM, mirroring /web-dist")
    ap.add_argument("--inventory", required=True, type=Path,
                    help="newline-delimited list of every file in /web-dist, relative paths")
    ap.add_argument("--routes", required=True, type=Path, help="scripts/web_routes.json")
    ap.add_argument("--backend-src", type=Path, default=None,
                    help="backend/src/main.rs, checked so the route table cannot silently rot")
    ap.add_argument("--expect-mode", default="", choices=["", "wasmpack", "dx"],
                    help="build shape the caller asked for; mismatch is an error")
    args = ap.parse_args()

    table_cfg = json.loads(args.routes.read_text(encoding="utf-8"))
    table = RouteTable(table_cfg)

    inventory = {
        line.strip() for line in args.inventory.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().endswith((".br", ".gz"))
    }
    if not inventory:
        print("FAIL: inventory is empty -- /web-dist has no files", file=sys.stderr)
        return 1

    verifier = Verifier(args.tree, inventory, table)

    roots = sorted(p for p in inventory if p.endswith(".html"))
    if not roots:
        print("FAIL: no HTML entry points found in the image", file=sys.stderr)
        return 1

    for rel in roots:
        if (args.tree / rel).exists():
            verifier.walk_html(rel)

    # Runtime-fetched URLs the static parser cannot follow.
    for url in table_cfg.get("runtime_assets", []):
        verifier.check_url(url, "(declared runtime asset)", "")

    verifier.check_wasm_imports()

    mode = detect_mode(inventory)
    findings = list(verifier.findings)
    findings += check_mode_invariants(mode, args.expect_mode, inventory, args.tree, table_cfg, verifier)
    findings += check_route_table_freshness(args.backend_src, table_cfg)

    fatal = [f for f in findings if f.is_fatal()]
    warn = [f for f in findings if not f.is_fatal()]

    for f in warn:
        print(f"  warn: {f}")
    if fatal:
        print("", file=sys.stderr)
        print(f"Asset-graph verification FAILED -- {len(fatal)} unservable reference(s):", file=sys.stderr)
        print("", file=sys.stderr)
        for f in fatal:
            print(f"  {f}", file=sys.stderr)
            print("", file=sys.stderr)
        counts = {}
        for f in fatal:
            counts[f.verdict] = counts.get(f.verdict, 0) + 1
        summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
        print(f"FAIL: mode={mode} roots={len(roots)} refs={verifier.ref_count} ({summary})", file=sys.stderr)
        return 1

    print(f"OK: mode={mode} roots={len(roots)} refs={verifier.ref_count} "
          f"js={len(verifier.visited_js)} wasm={len(verifier.visited_wasm)} "
          f"warnings={len(warn)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
