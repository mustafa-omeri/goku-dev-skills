---
name: diagram-design
description: 45 editoryal görsel tiple yazılım mimarisi, ER veri modelleri, sequence, C4 ve akış şemaları tasarlar; bağımsız HTML ve inline SVG üretir. Tetikleyiciler: "diyagram", "mimari şema", "şema çiz", "akış diyagramı", "diagram", "architecture diagram", "sequence diagram", "er diagram", "sankey", "wardley". Tetiklenmez: afiş/poster `canvas-design`'a, banner `banner-design`'a, sunum slaytı `slides`'a aittir. Tam sözlük: `.agent/rules/skill-trigger-routing.md`
license: MIT
metadata:
  version: "2.6"
---

# Diagram Design

Create diagrams as self-contained HTML files with inline SVG and an editorial design system.

Forty-five visual types. Semantic patterns describe behavior; type references describe layout.

---

## 0. First-time setup — style guide gate

**Before generating your first diagram in a new project, verify the style guide has been customized.**

Do not silently ship default-skinned diagrams into a branded project.

First resolve any project `.diagram-design` marker per [`references/profiles.md`](references/profiles.md); a successfully resolved marker selects its profile and bypasses this gate. That reference owns failures, the protected default, and save behavior.

Open [`references/style-guide.md`](references/style-guide.md) and check the default tokens. If they are still the shipped defaults (paper `#f5f5f5`, ink `#2d3142`, accent `#bf4520`), **pause and ask the user**:

> *"This is your first diagram in this project and the style guide is still default. Customize now? Options: (a) website URL, (b) installed skill, (c) local folder/design-system, (d) paste tokens, (e) keep default, (f) load saved profile."*

Then branch per the matching section of [`references/onboarding.md`](references/onboarding.md); for **(f)** follow [`references/profiles.md`](references/profiles.md).

**Once the style guide has been customized** (or the user explicitly chose default), skip this gate on later runs. A leading profile header names the copied-in active profile. Without a header, any semantic-role value or typography family differing from shipped defaults means **custom-unsaved**: skip the gate and offer to save it as a profile. All-default tokens with no marker/header trigger the gate. After onboarding, offer to save as a named client profile per `references/profiles.md`.

---

## 1. Philosophy

**The highest-quality move is usually deletion.**

Applied to schematics:

- Every node represents a distinct idea. Two nodes that always travel together are one node.
- Every connection carries information. If the relationship is obvious from layout, remove the line.
- Coral is **editorial, not a flag.** 1–2 focal nodes per diagram. Using it on 5 nodes erases the signal.
- The schematic isn't done when everything is added. It's done when nothing can be removed.

**Target density: 4/10.** Enough to be technically complete. Not so dense it needs a guide. Above 9 nodes, it's probably two diagrams.

---

## 2. When to Use

Use for any of the 45 visual types (§3) when a reader will learn more from a visual than from prose, a table, or a bulleted list.

**Don't use for:**

- Quick unicode diagrams → a separate plain-text tool such as wiretext. This skill doesn't ship one.
- Lists of things → table or bullets.
- Attribute-only before/after → table; topology changes → Architecture delta.
- One-shape "diagrams" → just write the sentence.

Before drawing, ask: *Would the reader learn more from this than from a well-written paragraph?* If no, don't draw.

---

## 3. Selection: semantic pattern, then visual type

When behavior, state, or risk carries the meaning, load [`references/semantic-patterns.md`](references/semantic-patterns.md) first, then pick the nearest visual type from [`references/core-guide.md`](references/core-guide.md) (45 types: `type-architecture.md`, `type-sequence.md`, `type-er.md`, `type-state.md`, `type-flowchart.md`, `type-data-flow.md`, `type-db-schema.md`, etc.). Load the chosen `references/type-*.md` before drawing; use [`references/animation.md`](references/animation.md) only when motion is requested.

Before rendering, state the plan briefly: chosen visual type, semantic pattern (if any), size preset, and complexity budget cuts.

---

## 4–9. Core Rules, Design System & Taste Gate

> Full 45-type table, Universal Anti-patterns, 6 Connector Rules, and Pre-Output Checklist: [`references/core-guide.md`](references/core-guide.md).

- **Design System:** [`references/style-guide.md`](references/style-guide.md) (`paper`, `ink`, `muted`, `accent`, `link` — max 2 coral accents; no shadows, max `rx=6–10`, Instrument Serif + Geist sans 600 + Geist Mono, no JetBrains Mono).
- **Primitives:** [`references/primitives-core.md`](references/primitives-core.md), [`references/primitive-icons.md`](references/primitive-icons.md), [`references/primitive-annotation.md`](references/primitive-annotation.md), [`references/primitive-terminal.md`](references/primitive-terminal.md).
- **6 Connector Rules:** Orthogonal `r=8` elbows, masked arrow labels (6–10px gap), ≥12px parallel offset, distinct fan attach points, no transit behind non-endpoint boxes, mask before node.
- **Complexity Budget & 4px Grid:** Max 9 nodes, 12 arrows, 2 coral accents, 2 callouts ([`references/layout-budget.md`](references/layout-budget.md)). Summary cards vary widths (`1.1fr 1fr 0.9fr`), 1px border, no shadow.
- **Pre-Output Verification:** `python3 scripts/self_check.py <file>` and (from repo checkout) `python3 <repo-root>/scripts/verify-geometry.py <file>`.

---

## 10. Templates & Variants

- Variants in `assets/`: `template.html` (minimal light), `template-dark.html`, `template-full.html` (editorial), `template-terminal.html`, `template-motion.html`.

---

## 11. Importing Existing Diagrams (draw.io, Mermaid, Excalidraw)

Route: `.drawio*` → [import-drawio.md](references/import-drawio.md) · `.mmd`/`.mermaid` → [import-mermaid.md](references/import-mermaid.md) · `.excalidraw` → [import-excalidraw.md](references/import-excalidraw.md).
Run `python3 scripts/drawio_extract.py <input>` / `mermaid_extract.py <input>` / `excalidraw_extract.py <input>`, set output dials (`html`/`svg`/`png`, size, detail, audience per [output-spec.md](references/output-spec.md)), redraw from scratch, and report the fidelity ledger.

---

## 12. Output

Always produce a single self-contained `.html` file:

- Embedded CSS (no external except Google Fonts)
- Inline SVG (no external images)
- Static by default; minimal inline JavaScript only for explicit animation controls/state

Renders correctly in any modern browser. Motion-enabled output must render its complete meaning without JavaScript; under `prefers-reduced-motion: reduce` it shows the complete static frame and hides/disables playback controls.

### Accessible SVG contract

Every diagram is an accessible figure by default (long form: [primitives-core.md § Accessible SVG contract](references/primitives-core.md#accessible-svg-contract)):

1. `<svg>` carries `role="img"` and `aria-labelledby` naming its `<title>` and `<desc>`.
2. `<title>` is the first child of `<svg>`, before `<defs>`.
3. IDs are `<slug>-title` / `<slug>-desc`, the slug matching the file (`loop`, `loop-dark`, `loop-full`); never bare `title` / `desc`.
4. `<title>` is the subject's short name, roughly the page `<h1>`, 60 characters or fewer.
5. `<desc>` is one sentence about the content, not the geometry.
6. Decorative-only SVG, such as the glyphs in `assets/icons.html`, carries `aria-hidden="true"` instead.

### Exporting to PNG / SVG

When the user asks to export, save, rasterize, or convert a generated diagram to `.png` or `.svg`, load [`references/export.md`](references/export.md) and follow the procedure there. Run the packaged helpers `scripts/export_svg.py` and `scripts/export_png.py`; the reference owns their arguments and availability checks. Both formats deliver the diagram only (the `<svg>` node) — editorial wrappers like cards and headers are dropped by design. Export is **manual** — never produce export files unprompted.

For an imported diagram, pixel dimensions come from the `viewBox` × scale factor, so its size decision belongs to §11, not to export. For any diagram that needs an exact frame (an OG card or a slide image), see [`export.md` § Sizing the export](references/export.md).
