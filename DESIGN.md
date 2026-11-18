---
name: AgonTrade (AgonTrade platform)
description: Honest crypto trading terminals — dense data and execution on a dark night-desk ground.
colors:
  night-ground: "#030407"
  night-raised: "#0b1118"
  night-tertiary: "#17202a"
  panel-ink: "#080d16"
  agon-cyan: "#00b2fc"
  agon-cyan-bright: "#7fd3ff"
  cyan-wash-ink: "#d2edff"
  ink-on-cyan: "#04101f"
  agon-blue: "#002b86"
  gain-green: "#3fcf9b"
  gain-green-bright: "#8de3bb"
  proof-gold: "#e7c078"
  proof-gold-muted: "#d0b06a"
  paper-text: "#edf3f8"
  muted-text: "#a7b3c1"
  placeholder-text: "#7d8b9a"
  loss-red: "#ff4757"
  caution-orange: "#ff6b35"
  focus-halo: "#04070c"
typography:
  display:
    fontFamily: "Inter Tight, Inter, sans-serif"
    fontSize: "clamp(3rem, 1.4rem + 6vw, 5rem)"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Inter Tight, Inter, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Inter, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.2
  body:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  body-ui:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.4
  label:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "0.08em"
  numeric:
    fontFamily: "IBM Plex Mono, SFMono-Regular, Consolas, monospace"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.4
    fontFeature: "tnum"
rounded:
  terminal: "8px"
  sm: "8px"
  tile: "10px"
  panel: "16px"
  chip: "999px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "10": "40px"
  "12": "48px"
  "16": "64px"
  "20": "80px"
  "24": "96px"
components:
  button-primary:
    backgroundColor: "{colors.agon-cyan}"
    textColor: "{colors.ink-on-cyan}"
    typography: "{typography.label}"
    rounded: "{rounded.tile}"
    padding: "13px 25px"
  button-outline:
    backgroundColor: "transparent"
    textColor: "{colors.paper-text}"
    rounded: "{rounded.tile}"
    padding: "13px 25px"
  nav-link-current:
    textColor: "{colors.cyan-wash-ink}"
    rounded: "{rounded.chip}"
  chip:
    textColor: "{colors.cyan-wash-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.chip}"
    padding: "4px 10px"
  panel:
    backgroundColor: "{colors.panel-ink}"
    textColor: "{colors.paper-text}"
    rounded: "{rounded.panel}"
    padding: "24px"
  terminal-panel:
    backgroundColor: "{colors.night-raised}"
    textColor: "{colors.paper-text}"
    rounded: "{rounded.terminal}"
    padding: "12px"
  input:
    backgroundColor: "{colors.night-ground}"
    textColor: "{colors.paper-text}"
    rounded: "{rounded.sm}"
    padding: "10px 12px"
---

# Design System: AgonTrade (AgonTrade platform)

<!-- Source of truth in code: AgonTrade_Frontend/css/eq-system.css (token foundation, loads last),
     landing.css (:root palette, .eq-panel surface set), eq-fx.css (motion). One system serves both
     brands; Agon differs only by name and logo files in brands/agon/images/. -->

## Overview

**Creative North Star: "The Night Desk"**

This is a trader's desk after hours. The ground is almost black (#030407), and instruments sit on it in quiet layers. Cyan light marks what is live or actionable; green is kept for one job, a gain. Gold marks what has been proven. Nothing is decorative for its own sake: every glow, edge, and number on the desk tells the trader something. The desk is calm because the trader is handling real money. Urgency comes from the data, not the chrome.

The system has two densities. The **marketing desk** (landing, business, guides) is spacious, with soft rounded glass panels, generous rhythm, and Inter Tight display type. The **terminal desk** (arbitrage, bots, markets) is dense: matrices, wide grouped tables, in-cell sparklines, and linked selection. It uses tighter corners, hairlines instead of glows, and more data per pixel. Both share one palette, one type family, one spacing scale, and one meaning per color.

Evidence matters more than atmosphere. Tabular figures, provenance labels, and the buy-and-hold comparison count as design elements here, not footnotes.

**Key Characteristics:**
- Near-black layered ground; depth comes from tonal surfaces and real-offset shadows, never neon halos.
- Cyan means action or live. Green means up or positive. Gold means proof, verified, or premium. Red means loss or danger.
- Inter for UI and body, Inter Tight for display, IBM Plex Mono with tabular numerals for figures.
- Dense terminals and spacious marketing pages, both on one 4px spacing scale.
- Accessibility floor built in: two-layer focus ring, an 11px minimum type size, 44px coarse-pointer targets, reduced-motion and forced-colors support.

## Colors

The palette is cool near-black with two warm-to-cool accents. Each accent owns one meaning and keeps it.

### Primary
- **Agon Cyan** (#00b2fc): the action and live color, taken from the logo's accent stroke. Use it for primary CTAs, live-data indicators, the current nav item, links, checkbox and range accents, and selection. It is 8.4:1 on the ground. Its washes and glows run at about 70% of the old mint opacity, because saturated cyan reads stronger than mint at the same alpha. It replaced Desk Mint (#3fcf9b) in the 2026-10-13 AgonTrade rebrand.
- **Bright Cyan** (#7fd3ff): the hover and focus partner. Use it for the focus ring, accent edges, and cyan text on dark when the base cyan is too saturated for small type.
- **Cyan Wash Ink** (#d2edff): text color inside cyan-washed pills and chips, such as the current nav link and status chips.
- **Ink on Cyan** (#04101f): text laid on a solid cyan fill (8.0:1).
- **Agon Blue** (#002b86): the logo's main stroke. It is too dark for text or edges on the ground (1.6:1), so it lives in large fills: section light fields, gradients and deep washes. Token `--accent-brand-deep` / `--eq-accent-deep`.

### Secondary
- **Proof Gold** (#e7c078): the proof color. Use it for verified results, research evidence, premium and business tiers, and marketplace "verified" marks. It appears on the business/white-label section as a wash (gold at 10%) with a gold edge (32%). **Proof Gold Muted** (#d0b06a) is the older landing variant; use it only where a gold glow already exists.

### Neutral
- **Night Ground** (#030407): page ground and the base of every surface. Deepened and neutralised on 2026-11-06 for contrast; the landing page runs one step deeper still (#020306).
- **Night Raised** (#0b1118): raised sections and the terminal panel fill.
- **Night Tertiary** (#17202a): tertiary surfaces, table header bands, and hover rows.
- **Panel Ink** (#080d16): the opaque top of the marketing panel gradient (rgba 8,13,22 at 0.96).
- **Paper Text** (#edf3f8): primary text.
- **Muted Text** (#a7b3c1, 9.4:1): secondary text. Raised from #8a98a8 on 2026-11-06 so the hierarchy reads white → cool grey → dim grey (#8794a4, meta) instead of three close greys.
- **Placeholder Text** (#7d8b9a): field placeholders (4.6:1 contrast).
- **Edges:** use quiet edges (rgba(211,223,236,0.16), 1.9:1) for internal divisions and strong edges (0.26 alpha, 2.6:1) for card and panel boundaries. The legacy `--glass-border` composited to 1.20:1 and is effectively invisible, so don't build new edges on it.

### Semantic
- **Gain Green** (#3fcf9b, bright #8de3bb): positive P&L, up deltas, wins, buy side, up candles, and the high end of heat scales. Tokens `--gain`, `--gain-light`, `--eq-gain`, `--tm-pos`. It is never the brand or a CTA. Success messages keep `--success-color` (also green).
- **Loss Red** (#ff4757): negative P&L, destructive actions, and errors.
- **Caution Orange** (#ff6b35): warnings, risk-limit proximity, and unverified or paper-only states. For small text on dark panels, use the lighter #ff8a5c (8.2:1). The terminal's `--tm-warn` uses it, so no warning ever reads as gold.

### Named Rules
**The One Meaning Rule.** Cyan means act or live. Green means up. Gold means proven. Red means loss. A color never borrows another's job: a "verified" badge is never cyan, a CTA is never green or gold, and a gain is never cyan.

**The Proof Gold Rule.** Gold appears only next to evidence: a walk-forward result, a verified marketplace listing, a research figure, or a paid tier. If you can't point to the receipt, it isn't gold.

**The Same Units Rule.** In terminals, the same heat scale, sign color, and unit appear in every panel. A green cell means the same thing in the funding matrix as in the spread screener.

## Typography

**Display Font:** Inter Tight (with Inter Tight Fallback, a metric-matched Arial)
**Body Font:** Inter (with Inter Fallback, system sans)
**Numeric/Mono Font:** IBM Plex Mono (with SFMono-Regular, Consolas)

**Delivery:** self-hosted from `/fonts`, Latin subset (covers EN/PT/ES), SIL OFL 1.1 (licences beside the files). Inter Tight and Inter are variable fonts (100–900); Plex Mono ships 400/500/600. Only Inter Tight is preloaded. Every stack lists a metric-matched "… Fallback" face second (local Arial / Courier New with `size-adjust` and ascent/descent overrides), so the swap moves no line breaks. 

**Character:** Inter Tight gives headlines a sharp, modern fintech voice without novelty letterforms; Inter is the workhorse text face, legible at 13–14px in dense tables. Plex Mono's tabular figures line up columns of money. The owner chose this pairing on 2026-10-09 over Space Grotesk + Plex Sans.

### Hierarchy
- **Display** (700, clamp 48→80px, 1.08, −0.028em): landing hero only.
- **Page title** (700, 36px / fluid 40→56px, 1.08): page titles.
- **Headline** (700, 28px, 1.2, −0.015em): section headings. Headings use `text-wrap: balance`.
- **Subhead** (600, 22px): subsection headings.
- **Title** (600, 18px): card titles and lead paragraphs.
- **Body** (400, 16px, 1.6): prose, capped at a 68ch measure on blog, guides, and legal pages.
- **Body UI** (400, 14px, 1.4): the app default inside terminals and forms. Secondary text is 13px; table meta and chip text are 12px.
- **Label** (600, 11px, +0.08em, uppercase): micro-labels and kickers. 11px is the legibility floor; nothing renders smaller.
- **Numeric** (Plex Mono, tabular-nums): every price, size, percentage, and timestamp.

### Named Rules
**The Tabular Rule.** Every figure that can sit in a column uses tabular numerals. Money that jitters while it updates reads as untrustworthy.

**The Eleven Floor Rule.** No text below 11px (0.6875rem), however dense the terminal.

## Layout

Spacing uses a 4px base: 4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48 / 64 / 80 / 96. The legacy CSS shipped 63 distinct spacing values; new work uses only the scale. Marketing sections breathe on a fluid rhythm of clamp(72px, 7vw, 112px), or clamp(48px, 4.5vw, 72px) when tight. Section grounds are atmospheric, not flat: each marketing section layers soft radial glows (cyan and Agon blue, a faint gold behind the research ledger) over a dark linear gradient, and neighbouring sections vary them so a long page doesn't scroll as one undifferentiated dark surface. The owner prefers this atmosphere; never replace it with flat fills. The landing (rebuilt 2026-11-06, `css/ag-landing.css`, scoped to `.ag-home`) opens on the arbitrage claim beside a WebGL 3D object (see Hero Object), then the real delayed terminal as the product shot. Sections are separated by a 6% white hairline as well as their light. The CSS coin orbit is no longer mounted on the landing.

Terminals use full width. Panels sit in a grid with 8–12px gutters, matrices can scroll horizontally with sticky first columns, and wide tables group their columns into collapsible sets. One selection drives every linked panel. The fixed header offsets anchor targets so headings aren't hidden underneath it. On coarse pointers, interactive targets grow to 44px. Below 1200px the nav collapses, and the current-page pill gets heavier because it loses its row context.

## Elevation & Depth

This is a hybrid system: tonal layering first, then real-offset shadows. Surfaces stack ground (#030407), raised (#0b1118), then tertiary (#17202a), with a 1px inset top highlight (rgba 255,255,255,0.04) that catches light like a bevel. Shadows always have a real vertical offset and soft blur. None is a zero-offset colored halo. Marketing panels get a faint cyan radial in the top-right corner (12%) as a light source. Terminals drop it.

### Shadow Vocabulary
- **elev-1** (`0 1px 2px rgba(0,0,0,.28), 0 2px 8px rgba(0,0,0,.20)`): chips, inputs, small tiles.
- **elev-2** (`0 2px 4px rgba(0,0,0,.30), 0 8px 24px rgba(0,0,0,.28)`): cards and dropdowns.
- **elev-3** (`0 4px 8px rgba(0,0,0,.32), 0 18px 48px rgba(0,0,0,.36)`): modals and popovers.
- **panel** (`0 24px 56px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.04)`): marketing panels.

### Named Rules
**The No Neon Rule.** Glows stay off terminal surfaces. A colored halo there competes with the heat-map cells that actually carry meaning.

## Shapes

Corners scale with distance from the data. Marketing panels are rounded 16–18px and tiles 10–12px (tightened from 22/14px on 2026-11-06 for a sharper feel). Buttons are full pills. Terminal panels are crisp (8px), with table cells and matrix cells square or at most 4px. Chips and nav links are full pills (999px). Avatars and status dots are circles. Borders are 1px hairlines, never thicker.

## Components

### Buttons
Sentence case, one weight, pill-shaped (changed 2026-11-06 from tracked uppercase; the owner's reference sites all set buttons this way).
- **Shape:** full pill, 48px tall (54px large). In terminals, use 8px corners and drop to the Body UI size.
- **Primary:** solid Agon Cyan (#00b2fc; hover #2cc1ff), text #03101e at 600. Inset white top highlight plus `0 10px 28px -8px rgba(0,178,252,.55)`, the one sanctioned cyan shadow, used only on primary CTAs. The arrow icon nudges 3px on hover.
- **Outline:** 1px rgba(146,177,164,.28) edge, near-transparent fill, light sage text.
- **Focus:** two-layer ring with a 2px dark halo (#04070c) inside and a 2px Bright Cyan ring outside. It's visible on any ground, including cyan fills.
- **Execute (terminal row action):** a cyan-outline button that fills to solid cyan on hover. It is the only cyan fill in a table row.

### Chips
- **Style:** pill, 12px label text, Cyan Wash Ink on a cyan wash (8%) with a cyan edge (22%). Gold variant for "verified" and Orange variant for "paper-only" or "unverified".

### Cards / Containers
- **Marketing panel:** 16–18px radius, vertical gradient from Panel Ink to Night Raised, faint cyan corner light, 1px hairline, panel shadow, 20–24px fluid padding.
- **Terminal panel:** 8px radius, flat Night Raised fill, strong-edge hairline, no radial glow, 12px padding, and a sticky header band in Night Tertiary carrying an uppercase Label title.

### Inputs / Fields
- **Style:** dark `color-scheme`, Night Ground fill, quiet-edge stroke, 8px radius, Placeholder Text at 4.6:1. Checkboxes, radios, and ranges inherit Agon Cyan through `accent-color`.
- **Focus:** the same two-layer cyan ring as buttons.
- **Disabled:** 50% opacity, `not-allowed` cursor.

### Navigation
- **Style:** pill links in Inter. Hover adds a neutral wash. The current page, driven by Dioxus Router's `aria-current="page"`, gets a cyan-wash pill (12%) with an inset cyan edge and Cyan Wash Ink text. On mobile (<1200px) the current pill is heavier (14%, 700 weight).

### Signature: Data Matrix (terminals)
Coin × exchange and exchange × exchange grids. Cells use tabular mono numerals on a diverging heat scale (red ← neutral → green) that stays identical across panels. Headers are sticky in both axes. Hovering crosshairs the row and column, and a click selects the cell and filters every linked panel. Provenance (source exchange, timestamp, delayed or live) sits in the panel header, never hidden.

### Hero Object (landing)
One WebGL2 fragment shader in `static/eq-hero3d.js`, no library: a chrome hexagonal Agon coin with the logo's G raised on its faces, standing inside a glass Möbius ribbon with a cyan grid and packets of light running along it, and two small coins (USDT, ETH) riding the ribbon. It is lit by a procedural studio (cyan key, Agon blue rim, white top strip) on a transparent canvas, follows the pointer slightly, renders only while visible, steps its resolution down on slow GPUs, renders one still frame under reduced motion, and falls back to a CSS hexagon without WebGL2. Three fact floats sit over it (venue/feed count, trade-only keys, net of fees), and a "Works with" strip of venue wordmarks closes the hero.

### Arbitrage Preview Panel (landing product shot)
The real terminal, delayed: a funding matrix (6 assets × 5 venues, diverging heat, tabular mono) over a "best net, after fees" table (best qualified row per kind, gross − fees = net with units, size at top, locked Execute). A provenance stamp above it shows the delay, screen time and venue count, and turns caution orange when the data is over 30 minutes old. It has four states: loading (final-size skeleton), ready, nothing clearing fees (said plainly), and unavailable (no numbers). It uses the terminal's own `.tm` styles, so a cell means the same thing as in the app.

### Research Ledger
A ruled table, never stat tiles: Tested · Result · Sample · Fails when. Results are in Proof Gold, and a finding awaiting re-audit is in caution orange. On phones each row becomes a labelled block. Numbers come from the research record verbatim.

### Capability List
A ruled two-column list with a title and one sentence per item. It replaced same-size icon cards.

### Venue Board (exchanges section)
A grid of exchange tiles, replacing the old table. Each tile has a monogram, the name and a feed status; perpetual and spot listings as bars scaled to the largest venue; and chips for taker fees (spot / perp) and the funding interval. It sorts by Most listed or Lowest fees, shows twelve tiles, and opens the rest on demand.

### Aurora Layer
One decorative `.eq-atmos` element per landing section: soft cyan and Agon blue light fields drift slowly (38s, alternating) over the section gradient, under a 56px grid that fades out radially. A modifier per section sets where the light comes from. It is still under reduced motion.

### Cookie Bar
A fixed bottom bar: one line of text, the policy link, and two equal-weight buttons (refuse and accept are the same size). The chat dock lifts above it while it shows. It never covers the hero.

## Do's and Don'ts

### Do:
- **Do** use the `--eq-*` tokens in `eq-system.css` for all new work: type scale, 4px spacing, edges, elevation, motion (`--eq-ease-out`, 90/160/240/420ms).
- **Do** use cyan for action and live state, green only for gains, and gold only beside evidence (The Proof Gold Rule).
- **Do** use tabular Plex Mono numerals for every figure, and show the buy-and-hold comparison and data provenance as first-class UI.
- **Do** keep terminals dense: matrices, grouped wide tables, in-cell sparklines, linked selection. Simplify the organization, never the data.
- **Do** honor `prefers-reduced-motion`, forced colors, the 11px floor, and 44px coarse-pointer targets.
- **Do** write the brand name as the exact word `AgonTrade` in frontend copy so the Agon build rewrite catches it.

### Don't:
- **Don't** use green as a brand or action color; it means a gain. Use `--accent-brand` / `--eq-accent` for brand and `--gain` / `--eq-gain` for gains, never raw hex.
- **Don't** put glows, radial lights, or marketing-size corners on terminal surfaces.
- **Don't** use the old `--glass-border` (1.20:1) for any edge you expect people to see.
- **Don't** strip focus outlines; the old landing CSS did, and eq-system.css exists partly to undo it.
- **Don't** put section numbers or eyebrow labels above headings; the heading carries itself.
- **Don't** set sentences in the 11px uppercase label style; sentences take the 12px meta size in sentence case.
- **Don't** use profit-promising imagery, such as rocket motifs, upward-only chart heroes, or money piles. Gold signals evidence, not wealth.
