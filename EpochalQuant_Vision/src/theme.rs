//! The app's stylesheet.
//!
//! Kept as one string rather than an asset file so the binary is
//! self-contained: a mobile bundle with no external asset to resolve has one
//! fewer way to ship broken.
//!
//! Two constraints shaped it. Everything is sized in `rem` and `%` so the
//! layout survives a phone's font-scaling accessibility setting, and tap
//! targets are at least 44px, which is the smallest reliably hittable control
//! on a touch screen.

pub const CSS: &str = r#"
:root {
  --bg: #060d18;
  --surface: #0e1826;
  --surface-2: #142132;
  --line: #1e2f45;
  --text: #e7eefb;
  --muted: #8ea3bf;
  --accent: #34d399;
  --accent-ink: #04241a;
  --warn: #fbbf24;
  --bad: #f87171;
  --good: #34d399;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, system-ui, sans-serif;
  font-size: 16px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

.app {
  max-width: 680px;
  margin: 0 auto;
  padding: 1rem 1rem 6rem 1rem;
}

.brand {
  font-size: 0.72rem;
  letter-spacing: 0.16em;
  font-weight: 800;
  color: var(--accent);
  margin: 0 0 0.25rem 0;
}

h1 { font-size: 1.5rem; margin: 0 0 0.5rem 0; line-height: 1.25; }
h2 { font-size: 1.1rem; margin: 1.5rem 0 0.5rem 0; }
h3 { font-size: 0.95rem; margin: 0 0 0.35rem 0; }
p  { margin: 0 0 0.75rem 0; }

.muted { color: var(--muted); font-size: 0.875rem; }
.tiny  { color: var(--muted); font-size: 0.78rem; }

.card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 1rem;
  margin: 0 0 0.85rem 0;
}

.row { display: flex; align-items: center; gap: 0.6rem; }
.between { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; }
.wrap { flex-wrap: wrap; }
.grow { flex: 1 1 auto; min-width: 0; }

label { display: block; font-size: 0.82rem; color: var(--muted); margin: 0 0 0.25rem 0; }

input[type="text"], input[type="password"], input[type="email"], input[type="number"] {
  width: 100%;
  min-height: 44px;
  padding: 0.6rem 0.7rem;
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-radius: 10px;
  color: var(--text);
  font-size: 1rem;
}
input:focus { outline: 2px solid var(--accent); outline-offset: 1px; }

.field { margin: 0 0 0.75rem 0; }
.fields-2 { display: flex; gap: 0.6rem; }
.fields-2 .field { flex: 1 1 0; }

button {
  min-height: 44px;
  padding: 0.7rem 1rem;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: var(--surface-2);
  color: var(--text);
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
}
button:disabled { opacity: 0.5; cursor: default; }
.primary { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
.block { width: 100%; }
.link { background: none; border: none; color: var(--accent); padding: 0.5rem 0; font-weight: 600; }

.file-drop {
  display: block;
  border: 2px dashed var(--line);
  border-radius: 14px;
  padding: 1.75rem 1rem;
  text-align: center;
  background: var(--surface);
  cursor: pointer;
}
.file-drop input { display: none; }
.file-drop .icon { font-size: 2rem; display: block; margin-bottom: 0.4rem; }

.pill {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  border: 1px solid var(--line);
  background: var(--surface-2);
}
.pill.good { color: var(--good); border-color: #14532d; background: #052e1d; }
.pill.fair { color: var(--warn); border-color: #4d3a0c; background: #2a2007; }
.pill.poor { color: var(--bad); border-color: #4c1d1d; background: #2a0f0f; }

.metric {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.75rem;
  padding: 0.6rem 0;
  border-top: 1px solid var(--line);
}
.metric:first-of-type { border-top: none; }
.metric .value { font-variant-numeric: tabular-nums; font-weight: 700; font-size: 1.05rem; white-space: nowrap; }
.metric.unavailable .value { color: var(--muted); font-weight: 600; }

.notice {
  border-left: 3px solid var(--warn);
  background: #1b1608;
  padding: 0.6rem 0.75rem;
  border-radius: 0 10px 10px 0;
  margin: 0 0 0.5rem 0;
  font-size: 0.85rem;
}
.notice.bad { border-left-color: var(--bad); background: #22100f; }
.notice.info { border-left-color: var(--accent); background: #07231a; }

.setup { border-top: 1px solid var(--line); padding: 0.75rem 0; }
.setup:first-of-type { border-top: none; }
.setup .name { font-weight: 700; }

table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.8rem; }
th, td { text-align: right; padding: 0.35rem 0.3rem; border-bottom: 1px solid var(--line); white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
th { color: var(--muted); font-weight: 600; }
.scroll-x { overflow-x: auto; -webkit-overflow-scrolling: touch; }
.scroll-y { max-height: 45vh; overflow-y: auto; }

.upsell {
  display: block;
  margin: 1.25rem 0 0.5rem 0;
  padding: 1rem;
  background: var(--accent);
  color: var(--accent-ink);
  border-radius: 12px;
  text-align: center;
  font-weight: 800;
  text-decoration: none;
}

.tabs {
  position: fixed;
  left: 0; right: 0; bottom: 0;
  display: flex;
  background: var(--surface);
  border-top: 1px solid var(--line);
  padding: 0.35rem 0.35rem calc(0.35rem + env(safe-area-inset-bottom, 0px)) 0.35rem;
  gap: 0.25rem;
}
.tabs button {
  flex: 1 1 0;
  border: none;
  background: none;
  color: var(--muted);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.4rem 0.2rem;
  min-height: 48px;
}
.tabs button.active { color: var(--accent); }
.tabs .glyph { display: block; font-size: 1.15rem; line-height: 1.2; }

.spinner {
  width: 1rem; height: 1rem;
  border: 2px solid var(--line);
  border-top-color: var(--accent);
  border-radius: 50%;
  display: inline-block;
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

@media (prefers-reduced-motion: reduce) {
  .spinner { animation: none; }
}

/* --- Analytics catalogue ------------------------------------------------ */

.tool-grid { display: flex; flex-direction: column; gap: 0.4rem; }
.tool {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  width: 100%;
  text-align: left;
  background: var(--surface-2);
}
.tool-label { flex: 1 1 auto; min-width: 0; font-weight: 600; }

.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; margin: 0 0 0.6rem 0; }
.chip {
  min-height: 38px;
  padding: 0.35rem 0.7rem;
  font-size: 0.8rem;
  border-radius: 999px;
  background: var(--surface-2);
  color: var(--muted);
}
.chip.active { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }

/* --- Plan checks -------------------------------------------------------- */

.check {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  padding: 0.45rem 0;
  border-top: 1px solid var(--line);
}
.check .pill { flex: 0 0 auto; }

/* --- Tappable glossary terms -------------------------------------------

   Underlined rather than coloured: the accent colour already means "action"
   in the tab bar and on the primary button, and a third meaning for it would
   make none of them legible. The question mark is what says "this explains
   itself", and it is inside the tap target rather than beside it so a thumb
   cannot miss.                                                            */

.explain {
  display: inline;
  min-height: 0;
  padding: 0;
  border: none;
  background: none;
  color: inherit;
  font: inherit;
  font-weight: inherit;
  text-decoration: underline dotted;
  text-underline-offset: 3px;
  cursor: pointer;
}
.explain-mark {
  display: inline-block;
  margin-left: 0.3rem;
  width: 1rem;
  height: 1rem;
  line-height: 1rem;
  text-align: center;
  border-radius: 50%;
  font-size: 0.65rem;
  font-weight: 800;
  background: var(--surface-2);
  color: var(--muted);
  vertical-align: 1px;
}

/* --- Explanation sheet -------------------------------------------------- */

.sheet-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(3, 8, 15, 0.72);
  z-index: 20;
}
.sheet {
  position: fixed;
  left: 0; right: 0; bottom: 0;
  z-index: 21;
  max-height: 80vh;
  overflow-y: auto;
  background: var(--surface);
  border-top: 1px solid var(--line);
  border-radius: 16px 16px 0 0;
  padding: 1rem 1rem calc(1.5rem + env(safe-area-inset-bottom, 0px)) 1rem;
}
.sheet h3 { color: var(--accent); font-size: 0.8rem; letter-spacing: 0.04em; text-transform: uppercase; }
"#;
