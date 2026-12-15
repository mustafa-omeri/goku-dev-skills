# UI Polish — 16-Skill Sorumluluk Matrisi & 9 Aşamalı İcra Detayı

> Bu dosya `.agent/skills/ui-polish/SKILL.md` kuralının detay referansıdır.

## 1. 16-Skill Bileşen & Arayüz Katmanı Matrisi

| Arayüz Katmanı | Yetkili Skill | Varlık / Script / Referans |
|---|---|---|
| Estetik Vizyon | `canvas-design` | `SKILL.md` (Design Philosophy) |
| Fontlar & Tipografi | `canvas-design` + `ui-ux-pro-max` | `canvas-fonts/` (29 aile) + `typography.csv` (74 eşleşme) |
| 3-Tier Token & Renkler | `design-system` + `ui-polish` | `generate-tokens.cjs` + `ui-polish/references/themes.css` |
| Header & Menüler | `frontend-design` | `component-themes/navbars/`, `component-themes/menus/` |
| Sidebar & Kabuk | `frontend-design` + `ui-styling` | `component-themes/sidebars/` (8 tema; mobilde Bottom Nav + Drawer) |
| İskelet Ekranlar | `ui-polish` + `design-system` | `themes.css` (`.skeleton`) + `states-and-variants.md` |
| Kartlar & Listeler | `frontend-design` + `ui-ux-pro-max` | `component-themes/cards/` (10 tema) + `tabular-nums` |
| Giriş & Modallar | `frontend-design` + `ui-styling` | `component-themes/logins/` (16 tema; `overscroll-contain` + body scroll lock) |
| Footer | `frontend-design` | `component-themes/footers/` (15 tema) |
| Dashboard Yerleşimi | `frontend-design` | `dashboard-theme/` (18 şablon) |
| Akordeon & Parallaks | `frontend-design` | `component-themes/accordions/`, `component-themes/parallax/` |
| İkonografi | `ui-ux-pro-max` | `data/icons.csv` (105 SVG ikon; emoji yasak) |
| Hareket & 3D | `ui-ux-pro-max` | `emil-kowalski-motion-playbook.md`, `three-r3f-performance-rubric.md` |
| Form UX & Tailwind | `ui-ux-pro-max` + `ui-styling` | `ux-guidelines.csv`, `shadcn_add.py`, `tailwind_config_gen.py` |
| Mock Görsel & Banner | `mock-asset-provider` + `banner-design` | `fetch_assets.py`, `assets.mjs`, `banner-design-system.md` |
| Tur, IDE, React, i18n | İlgili uzman skill | `scaffold_tour.py`, `web-ide-ux-architect`, `react-best-practices`, `i18n_checker.py` |
| Rehber & Toast | `ui-polish` | `rehber_design.md` -> `kullanici_rehberi.html` · `transferred_sileo.md` (`/ui-toast`) |

## 2. Faz 5 Auth/Login & Popup Mimari Standartları
- **Mimari A (Split-Hero Dual-Pane):** `max-w-[1020px] grid lg:grid-cols-12` (Sol `col-span-5` vitrin + Sağ `col-span-7` form).
- **Mimari B (Sliding-Hero Overlay Switcher):** `max-w-[960px] min-h-[620px] border-8 border-white rounded-[24px]` + kayan vitrin kapağı.
- **Popup / Hub:** Sticky Header + Segmented Omnibar → Raised Content Cards → Sticky Bottom Action Bar.
