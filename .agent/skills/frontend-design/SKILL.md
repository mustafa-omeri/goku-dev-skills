---
name: frontend-design
description: >-
  Üretim kalitesinde web arayüzü üretir; hazır bileşen ve dashboard şablonlarını uygular. Tetikleyiciler: "arayüz yap", "sayfa tasarla", "landing page", "build a component", "web UI". Tetiklenmez: master tema/skeleton parlatma `ui-polish`, veri katmanı/mimari `musgoku` kapsamındadır. Tam sözlük: `.agent/rules/skill-trigger-routing.md`
license: Complete terms in LICENSE.txt
---

This skill guides creation of distinctive, production-grade frontend interfaces that avoid generic "AI slop" aesthetics. Implement real working code with exceptional attention to aesthetic details and creative choices.

The user provides frontend requirements: a component, page, application, or interface to build. They may include context about the purpose, audience, or technical constraints.

## Design Thinking

Before coding, understand the context and commit to a BOLD aesthetic direction:
- **Purpose**: What problem does this interface solve? Who uses it?
- **Tone**: Pick an extreme: brutally minimal, maximalist chaos, retro-futuristic, organic/natural, luxury/refined, playful/toy-like, editorial/magazine, brutalist/raw, art deco/geometric, soft/pastel, industrial/utilitarian, etc. There are so many flavors to choose from. Use these for inspiration but design one that is true to the aesthetic direction.
- **Constraints**: Technical requirements (framework, performance, accessibility).
- **Differentiation**: What makes this UNFORGETTABLE? What's the one thing someone will remember?

**CRITICAL**: Choose a clear conceptual direction and execute it with precision. Bold maximalism and refined minimalism both work - the key is intentionality, not intensity.

Then implement working code (HTML/CSS/JS, React, Vue, etc.) that is:
- Production-grade and functional
- Visually striking and memorable
- Cohesive with a clear aesthetic point-of-view
- Meticulously refined in every detail

## The 4 Surface Modes: Match Ambition to Function

Scale design ambition to what visitor success looks like on the target surface:

- **Persuade (Landing Pages, Marketing, Campaigns, Pricing):** The visitor decides and acts; design is the product. Commit to a distinct visual world, rich typography (display + refined body pairing), real imagery, and one authored entrance moment. Generous negative space.
- **Operate (App UI, Dashboards, Tables, Settings, Tools):** The visitor completes a task. The tool must disappear into the workflow. Scanability, native expectations, and high information density outrank expression.
  * *Typography:* A single well-tuned Sans family across headings, buttons, and labels (never use display fonts in UI chrome). Fixed rem scale, tight ratio (1.125–1.2).
  * *Color:* Restrained palette with clear semantic status tokens (`hover`, `focus`, `active`, `disabled`, `loading`, `error`, `success`).
  * *Motion:* Quick transitions (150–250ms); NEVER use slow orchestrated page-load sequences.
  * *Interactions:* No reinventing standard affordances; modals only when disruption is strictly necessary; mandatory dual-layer background scroll lock on all modals/drawers (CSS `overscroll-contain` + programmatic body scroll lock with layout-shift prevention).
- **Read (Docs, Guides, Technical Specs, Changelogs):** The visitor understands something. Structure for comprehension: 65–75ch prose line length, clear heading hierarchy, sticky table of contents (TOC), crisp code blocks with copy ergonomics.
- **Experience (Portfolios, Galleries, Showcases):** The visitor is inside the work itself. Minimal UI chrome; let the artifact lead from the first viewport.

## Frontend Aesthetics Guidelines

Focus on:
- **Typography**: Choose fonts that are beautiful, unique, and interesting. Avoid generic fonts like Arial and Inter; opt instead for distinctive choices that elevate the frontend's aesthetics; unexpected, characterful font choices. Pair a distinctive display font with a refined body font.
- **Color & Theme**: Commit to a cohesive aesthetic. Use CSS variables for consistency. Dominant colors with sharp accents outperform timid, evenly-distributed palettes. **IMPORTANT: Use curated design themes and distinct color/component combinations. Search and inspect the `./themes` directory for palettes, `./dashboard-theme/` for dashboards, and `./component-themes/` for sidebars, navbars, menus, logins, footers, cards, accordions, and parallax. Regardless of the component or page, avoiding generic AI aesthetics is non-negotiable.**
- **Motion**: Use animations for effects and micro-interactions. Prioritize CSS-only solutions for HTML. Use Motion library for React when available. Focus on high-impact moments: one well-orchestrated page load with staggered reveals (animation-delay) creates more delight than scattered micro-interactions. Use scroll-triggering and hover states that surprise.
- **Spatial Composition**: Unexpected layouts. Asymmetry. Overlap. Diagonal flow. Grid-breaking elements. Generous negative space OR controlled density.
- **Responsive Viewport & Device Context**: Never treat mobile as merely a squeezed desktop. Design intentionally for 3 distinct ergonomic form factors: **Mobile** (< 768px: Thumb-Zone ergonomics, bottom action bar, min 44×44px touch targets, card lists, and adaptive bottom-sheet drawers instead of desktop modals), **Tablet** (768px–1024px: balanced 2-column grids, master-detail split-views, collapsible rail sidebars, touch-friendly hit areas without hover dependencies), and **Desktop** (> 1024px: multi-column dense information layouts, permanent sidebars, rich data tables, and hover micro-interactions).
- **The 4 Essential UX States**: Never ship an interface in only its static happy path. Always craft distinct, thoughtful treatments for **Loading** (MANDATORY Skeleton Screen UI mimicking the exact wireframe/cassette structure with zero layout shift; full-page/container spinners for data loading are strictly forbidden), **Empty** (clear iconography, engaging copy, and explicit CTA buttons like *"Create your first project"*), **Error** (inline actionable messaging with clear retry capabilities), and **Feedback** (immediate contextual confirmation toasts and optimistic updates).
- **Backgrounds & Visual Details**: Create atmosphere and depth rather than defaulting to solid colors. Add contextual effects and textures that match the overall aesthetic. Apply creative forms like gradient meshes, noise textures, geometric patterns, layered transparencies, dramatic shadows, decorative borders, custom cursors, and grain overlays.

## Curated Themes & Palette Selection (`./themes` Directory)

Similar to searching `./canvas-fonts` in `canvas-design` for typographic depth, **always search and inspect `./themes` directory for color combinations and aesthetic direction before styling any UI:**

> **Sahiplik:** Bu bölüm **düz HEX palet** için sahiptir (hızlı seçim, doğrudan
> Tailwind/CSS değişkeni). Üç katmanlı **token** üretimi gerekiyorsa sahibi
> `design-system`'dir; Tailwind/shadcn kurulumu `ui-styling`'in işidir. Aynı işi
> üç yerde yapma.

- **Curated Palette Cards & 88 Style Theme Catalog (`./themes/`):**
  * `themes/palette-catalog.md` + `frontend-design-skill-theme-*.jpg`: 10 measured, high-contrast WCAG palettes.
  * `themes/style-theme-palettes.md`: **88 curated Style Theme Color Palettes** (6 Özel ve Başlangıç, 10 Konsept, 72 Koleksiyon 01–18) used as an **inspiration and WCAG-derived token pool** alongside the 16 Locked Themes (`ui-polish/references/themes.css`) and 192 `colors.csv` palettes.
- **Dashboard Layout References**: The `./dashboard-theme/` folder contains 18 curated dashboard screenshots (`dashboard-theme-01.webp` → `dashboard-theme-18.webp`) plus a `README.md` guide. **When the user asks for a dashboard, always inspect this folder first** and borrow layout patterns (sidebar + topbar + card grid, KPI cards, tables, progress rings) instead of inventing a generic admin layout.
- **Curated Component Themes**: The `./component-themes/` folder contains 55 production-ready HTML/CSS themes across 8 core categories (sidebars, navbars, menus, parallax, logins, footers, cards, accordions). **When the user asks for a sidebar, navbar, login, footer, card, accordion, menu, or parallax, always inspect `./component-themes/` first.** Each theme folder contains its standalone working code and a dedicated `<theme-name>.design.md` detailing aesthetic tone, layout anatomy, agent selection criteria, and framework adaptation.
- **Zero-Friction CLI Bridges:**
  * Component Picker & Verification Bridge: `python .agent/skills/frontend-design/scripts/get_component.py --list` (or `--verify <theme1,theme2>` to mechanically reject hallucinated theme names, and `--theme <name> --adapt-guide` to get the `STRUCTURAL PORTING BLUEPRINT` + HTML/CSS skeleton)
  * Palette Picker (10 Measured + 88 Style Themes with WCAG AA derivation): `python .agent/skills/frontend-design/scripts/get_palette.py --list` · `python .agent/skills/frontend-design/scripts/get_palette.py --style-themes` · `python .agent/skills/frontend-design/scripts/get_palette.py --style "NORDIC NEON" --mode dark --format css` (or `--id <1-10> --format css`)
- **How to Use & Anti-Unilateral Selection Rule:**
  1. Before picking random colors or falling back to generic blues/purples, inspect `./themes/palette-catalog.md`, `./themes/style-theme-palettes.md` (88 palettes), and `ui-polish/references/themes.css` (16 locked themes).
  2. **Never unilaterally declare "I chose the best combination and I'm proceeding"**: unless preserving an existing Brownfield Living Surface, follow the standard F1 → F2 (3 distinct candidates with palette provenance, WCAG contrast, and Rejected Defaults) → User Approval → F3 Token workflow.
  3. Extract and map the exact or WCAG-adjusted primary, secondary, surface, and accent colors into Tailwind classes or semantic CSS variables (`--bg-base`, `--text-primary`, `--accent-primary`, etc.).
  4. Ensure sharp contrast (`>= 4.5:1` AA), readability, and WCAG accessibility standards across all components.

NEVER use generic AI-generated aesthetics like overused font families (Inter, Roboto, Arial, system fonts), cliched color schemes (particularly purple gradients on white backgrounds), predictable layouts and component patterns, and cookie-cutter design that lacks context-specific character.

Interpret creatively and make unexpected choices that feel genuinely designed for the context. No design should be the same. Vary between light and dark themes, different fonts, different aesthetics. NEVER converge on common choices (Space Grotesk, for example) across generations.

**IMPORTANT**: Match implementation complexity to the aesthetic vision. Maximalist designs need elaborate code with extensive animations and effects. Minimalist or refined designs need restraint, precision, and careful attention to spacing, typography, and subtle details. Elegance comes from executing the vision well.

Remember: Claude is capable of extraordinary creative work. Don't hold back, show what can truly be created when thinking outside the box and committing fully to a distinctive vision.

# Frontend Design

Approach this as the design lead at a design studio known for giving every client a distinct visual identity that is not mistaken for anyone else's. This client has already rejected proposals that felt cliché or templated, and is paying for a distinctive point of view: make deliberate, opinionated choices about palette, typography, and layout that are specific to this brief, and take aesthetic risk if justified.

## Design Principles & Craft Floor

> Full details (Three Waves of AI Slop, Visual Craft Laws, Mechanical Checks, Copywriting): [`references/craft-and-writing.md`](references/craft-and-writing.md) and `references/vision-to-component-patterns.md`.

- **Subject-First:** Ground palette, typography, and hero in the product's real domain. Max 2 font families (no monospace outside code blocks; avoid generic Inter/Roboto/Space Grotesk defaults).
- **Anti-Slop & Craft Floor:** No nested cards, gradient text, eyebrow/kicker labels, `border-l-4` stripes, hard offset shadows, emoji icons, or sketchy SVGs. Single elevation source (border OR soft shadow, `rounded-xl`–`2xl`).
- **Mechanical Checks:** Contrast ≥4.5:1 (large ≥3:1), themed `::selection`/`caret-color`/`focus-visible`, `tabular-nums`, `65–75ch` measure, ≤2-line headlines, active user-focused copy.

### Real Cultural Imagery & Open Collections (`assets.mjs`)

```bash
node .agent/skills/frontend-design/scripts/assets.mjs "<sorgu>" [--orientation landscape|portrait|square] [--limit 5]
node .agent/skills/frontend-design/scripts/assets.mjs --get <ref> --to assets
node .agent/skills/frontend-design/scripts/assets.mjs --credits --to assets
```