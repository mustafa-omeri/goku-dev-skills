---
name: ui-polish
description: >-
  Master UI Orkestratörü; 16 kilitli tema, skeleton ve 375px responsive ile arayüz inşa eder. Tetikleyiciler: "/ui-polish", "ui polish", "[UI-POLISH]", "arayüz parlat", "polish ui", "skeleton". Tetiklenmez: backend API/DB `musgoku` kapsamındadır. Tam sözlük: `.agent/rules/skill-trigger-routing.md`
---

# UI Polish & Master Design Orchestrator (`/ui-polish`)

Bu yetenek, web ve mobil arayüzlerin yüzeysel CSS rötuşlarıyla değil; `.agent/skills/` altındaki **tüm 16 UI & UX tasarım becerisini** deterministik bir sırayla orkestre eden, **16 resmi kilitli temayı**, geometry-matched skeleton ekranlarını ve standart kullanıcı rehberini (`rehber_design.md` -> `kullanici_rehberi.html`) hayata geçiren **Baş Tasarım Mühendisi ve Skillset Orkestratörü (Master Orchestrator)** protokolüdür.

---

## 0. Çalışma Modu Tespiti ve Brownfield İstisnası

Ajan tek satır CSS veya bileşen kodu değiştirmeden önce projenin çalışma modunu belirler:

| Durum | Aktif Mod | Zorunlu Davranış |
|---|---|---|
| Proje kökünde `DESIGN.md` **yok** VE projede çalışan mevcut arayüz **var** (Brownfield) | **1. Hızlı Baseline & Dönüşüm Modu (`mode: baseline`)** | 💡 **Karar A1 İstisnası:** Kullanıcının açıkça `/ui-polish` çağırması tasarıma dokunma onayıdır. Ajan önce 1 dakikalık hızlı analizle mevcut durumu `<repo-kök>/DESIGN.md` (`mode: baseline`) olarak çıkarıp anti-referans yapar, ardından **duraksamadan doğrudan dönüşüm ve iyileştirme adımlarına (Faz 1–9) geçer**. (Dokunmama kuralı yalnızca rutin özellik geliştirme oturumlarında geçerlidir). |
| Proje kökünde `DESIGN.md` **yok** VE proje sıfırdan kuruluyor (Greenfield) | **2. Keşif & Tasarım Modu (`mode: crafted`)** | Faz 1 Keşif → Faz 2 Kreatif Yön (1 birincil + 2 alternatif tema) → Faz 3–9 tam icra akışı. |
| Proje kökünde `DESIGN.md` **var** VE normal `/ui-polish` çağrıldı | **3. İyileştirme & Yapısal Dönüşüm Modu (`Refinement & Structural Upgrade`)** | Mevcut `DESIGN.md` sözleşmesinin **renk/tipografi tokenlarına (%100 Palet Sadakati)** sadık kalınır; ancak **mevcut sıkıcı/dar DOM iskeleti korunmaz!** Seçilen `frontend-design/component-themes/` şablonunun çok katmanlı yapısal mimarisi (Split-Hero, Bento Grid, Segmented Switcher, Katmanlı Kart Hub'ı) projenin Living Surface renkleriyle JSX/TSX'e port edilir. ⛔ **Yaşayan Yüzey Önceliği (Living Surface Supremacy) vs Kozmetik Mikro-Rötuş Yasağı:** Palet sadakati yalnızca renk ve yüzey modunu (Light/Dark/Split) korur; mevcut ekrandaki tek sütunlu dar kutuyu (`max-w-[440px]` / `max-w-md`) olduğu gibi bırakıp sadece `pl-10`, `shadow-sm` veya `aria-*` değiştirerek işi bitirmek (**Cosmetic Micro-Diff Slop**) ve `E12` kapısını tetiklemek **AĞIR ZANAAT İHLALİDİR**. |
| Proje kökünde `DESIGN.md` **var** VE kullanıcı açıkça `"tasarımı değiştir / yeniden tasarla"` dedi | **4. Yeniden Tasarım Modu (`mode: redesign`)** | `PRODUCT.md` korunur; eski `DESIGN.md` anti-referans kabul edilerek yeni yön seçilir ve tüm arayüz dönüştürülür. |
| Kullanıcı açıkça `"/ui-polish --skeleton"` veya `"skeleton entegre et"` dedi | **5. Cerrahi Skeleton Kaset Modu (`mode: skeleton-only`)** | Tüm sayfayı yeniden tasarlamak yerine doğrudan hedef bileşenin kaset yapısını (geometry-matched skeleton) kurar; sıfır CLS, semantik tema token'ları ve themes.css shimmer motorunu bağlar. |

---

## 0.1 Doğrudan Bileşen Teması Kilitleme Bayrağı (`--<theme-name>` / `--theme=<name>`)

Kullanıcı `/ui-polish` komutuna doğrudan 56 bileşen temasından (`component-themes/`) veya 18 dashboard temasından (`dashboard-theme/`) birinin adını bayrak olarak eklediğinde (örn: `/ui-polish TODO-LOGIN-POLISH TODO-POPUP-POLISH TODO-AUTH-SIGNUP --sliding-hero-auth-switcher-login` veya `--sliding-dual-auth-toggle-login` veya `--dark-slate-dock-sidebar`):

1. **Mutlak Kullanıcı Tema Kilidi (Pinned Component Theme):** Ajan bu bayrağı kesin ve bağlayıcı bir direktif kabul eder. İlgili kategori (Login, Sidebar, Card vb.) için başka bir varsayılan tema seçemez.
2. **Karakteristik Hareket ve Yapısal Portlama Zorunluluğu:** Ajan koda dokunmadan önce `python .agent/skills/frontend-design/scripts/get_component.py --theme <tema-adi> --adapt-guide` komutunu çalıştırarak o temanın **özgün DOM ve CSS hareket mekaniğini** (örn: `sliding-hero-auth-switcher-login` için sağdan sola kayan `%50` genişlikli `.card-bg` vitrin kapağı ve kapak içi hap butonu) okur ve projeye birebir port eder.
3. **Receipt Eşleşmesi:** Ön Uçuş Makbuzu 3. satırında (`Selected Component Themes`) bu tema adı yer almalı ve `--verify` denetiminden geçmiş olmalıdır.
4. **Görsel Sadakat, 2-Kademeli Görsel Üretimi ve Buton Yerleşim Standartları (W6 / E13):**
   - **Fotoğraf Vitrini ve 2-Kademeli Üretim (W6):** Vitrin kapağında veya vitrin sütununda düz siyah/koyu zemin (`#252528`, `bg-black`, `bg-zinc-950`) kullanmak KESİNLİKLE YASAKTIR (Pitch-Black Slop - W6). ⛔ Rastgele Picsum hash'leri (`picsum.photos/seed/...`) anlamsal eşleşme yapmadığı için KESİNLİKLE KULLANILMAZ! Ajan, projenin arketipine uygun atmosferik 1200×800 görseli iki yöntemden biriyle temin eder ve `public/assets/auth/hero.jpg` konumuna kaydeder:
     * *Yöntem A (Antigravity IDE - Birincil):* `invoke_subagent` ile `image-generator` alt ajanı çağrılır (`Prompt: 'Generate a high-res atmospheric editorial photograph for <proje-adı> (<arketip>), 1200x800 landscape, save to public/assets/auth/hero.jpg'`).
     * *Yöntem B (Yerel CLI Aracı):* `python .agent/skills/mock-asset-provider/scripts/generate_auth_hero.py --archetype <arketip> --project-name <ad> --output public/assets/auth/hero.jpg` çalıştırılır.
     Zemine `background: url('/assets/auth/hero.jpg') center/cover no-repeat;` üzerine `bg-gradient-to-t from-black/75 via-black/35 to-black/20` karartma scrim'i eklenir. Vitrinde 3 özellik kartı doldurulmaz; yalnızca ortalanmış başlık, 1 satır slogan ve outline pill buton yer alır.
   - **Uydurma Magic Link ve Çift Katmanlı Buton Yasağı (E13):** Zaten "Giriş Yap" / "Kayıt Ol" varken, formun içine "Şifre ile Giriş" / "Magic Link" gibi gereksiz ikinci bir alt seçici veya uydurma Magic Link sekmeleri/modalları koymak KESİNLİKLE YASAKTIR (`check_design_slop.py` `E13` kapısı `exit 1` ile bloke eder). Giriş ekranı daima doğrudan E-posta + Şifre ile açılır. Standart akış: Form Alanları -> `[x] Remember me` + `Forgot password?` yardımcı satırı -> Tam genişlikli `LOGIN` / `SIGN UP` butonu -> `── Or ──` bölücüsü -> `Google` ve `GitHub` sosyal butonlarıdır.

---

## 1. ZORUNLU ÖN UÇUŞ MAKBUZU (MANDATORY EXECUTION RECEIPT)

Ajan, kod yazmaya başlamadan önce terminalde `get_component.py --verify` ve `--adapt-guide` komutlarını çalıştırıp doğrulamak ve ekrana aşağıdaki **7 satırlık bağlayıcı makbuzu** basmak zorundadır:

> ⛔ **Uydurma Tema Yasağı (`--verify` Zorunluluğu):** 3. satıra katalogda olmayan hayali tema isimleri (`compact-tactile-credentials`, `tactile-card-hub`, `segmented-pill-control` vb.) yazmak KESİNLİKLE YASAKTIR. Makbuzu basmadan önce `python .agent/skills/frontend-design/scripts/get_component.py --verify <tema1,tema2>` komutu çalıştırılıp `[OK]` çıktısı alınmalı ve `python .agent/skills/frontend-design/scripts/get_component.py --theme <tema-adi> --adapt-guide` ile gerçek HTML/CSS iskeleti okunmalıdır.

```markdown
### 🚀 UI-POLISH MASTER ORCHESTRATION RECEIPT
1. **Detected Project Archetype:** [SaaS Analytics / Logistics & BI / FinTech / EdTech / E-Commerce / Docs & Tools]
2. **Selected Locked Theme & Palette Inspiration (3 Candidates + Rationale):** [1 Birincil Aday (Örn: #08 MARITIME AMBER veya Style Theme: NORDIC NEON -> WCAG türetimi) + 2 Alternatif Aday + esinlenilen palet/eleme gerekçesi; kullanıcı onayı olmadan tek-taraflı kilitlenmez]
3. **Selected Component Themes (frontend-design --verify PASS):** [Logins: split-hero-cloud-storage-login, Sidebar: dark-slate-dock-sidebar, Cards: expandable-summary-metric-card, Nav: floating-pill-marker-navbar]
4. **Invoked UI/UX Skills:** [canvas-design (manifesto & font), ui-ux-pro-max (icons & motion), design-system (tokens), mock-asset-provider (avatars)]
5. **Viewport-Native Mobile Transformations (375px):** [Desktop Sidebar -> Bottom Tab Bar + Sheet Drawer; Data Table -> Stacked Summary Cards]
6. **Top 10 High-Impact UI Flaws Targeted:** [1..10 somut zanaat, yapısal iskelet ve UX kusuru listesi]
7. **Structural Architecture Transformation (Before DOM -> After DOM):** [Örn: LoginPage: Tek sütunlu dar max-w-[440px] kutu -> 2 sütunlu Split-Hero Dual-Pane max-w-[1020px] grid lg:grid-cols-12 (Sol lg:col-span-5 Vitrin + Sağ lg:col-span-7 Form)]
```

Bu makbuz basılmadan koda dokunulması zanaat ihlali sayılır.

---

## 2. BİLEŞEN, ARAYÜZ KATMANI VE SKILL SORUMLULUK MATRİSİ

> Tam 16-skill tablosu ve Auth/Popup DOM mimari detayları: [`references/master-workflow-details.md`](references/master-workflow-details.md)

Her katman tek yetkili skill'e aittir: `canvas-design` (estetik/font), `design-system` (3-tier token), `frontend-design` (`component-themes/`, `dashboard-theme/`), `ui-styling` (Tailwind/shadcn), `ui-ux-pro-max` (ikon, motion, form UX), `mock-asset-provider` (`fetch_assets.py`), `react-best-practices` (re-render), `i18n-localization` (`i18n_checker.py`), `ui-polish` (`.skeleton` shimmer, `rehber_design.md`, `transferred_sileo.md`).

## 2.1 Cerrahi Skeleton Kaset Entegrasyonu (`/ui-polish --skeleton`)
1. Hedef DOM boyutunu ölç (Zero-CLS).
2. `ui-polish/references/themes.css` `.skeleton` shimmer + `ui-styling/references/shadcn-components.md` kasetini bağla.
3. Semantik token (`--bg-surface`, `--bg-card`) + `aria-busy="true"` ekle; `check_design_slop.py` ile spinner (`W4`) olmadığını doğrula.

## 2.2 Bildirim Standardı (`/ui-toast`)
Varsayılan motor **Sileo** (`references/transferred_sileo.md`), 6 pozisyon (`top-right` varsayılan), yay fiziği (`stiffness: 380, damping: 28, bounce: 0.25`).

---

## 3. DOKUZ AŞAMALI MASTER İCRA AKIŞI (FAZ 1 – FAZ 9)

1. **Faz 1 (Keşif):** `PRODUCT.md`/`PROJECT_BRIEF.md`/`brand-guidelines.md` oku; brownfield'da `DESIGN.md (mode: baseline)` çıkar.
2. **Faz 2 (Kreatif Yön):** `canvas-design` manifestosu + Display/Body font çifti (kod bloğu dışı mono yasak).
3. **Faz 3 (Token & Tema):** Mevcut `DESIGN.md` ezilmez (`E7`/`E14`/`E15` yasak). `themes.css` + `style-theme-palettes.md` + `palette-catalog.md` + `colors.csv` havuzundan **3 alternatif** sunup kullanıcı onayı al.
4. **Faz 4 (Navigasyon):** `component-themes/sidebars/` seç; mobilde (`375px`) Bottom Nav + Drawer kur.
5. **Faz 5 (Bileşen Enjeksiyonu):** `get_component.py --theme <tema> --adapt-guide` ile çek; tam sayfa Auth'da Split-Hero veya Sliding-Hero (`E12`) kur, tablolarda `tabular-nums`, asenkron kaplarda `.skeleton` kullan.
6. **Faz 6 (Mikro-Etkileşim & Performans):** 150–250ms yay geçişi + `icons.csv` SVG + `react-best-practices`.
7. **Faz 7 (Görseller & Tur):** `fetch_assets.py` / `assets.mjs`, `banner-design`, `scaffold_tour.py`.
8. **Faz 8 (Kullanıcı Rehberi):** `rehber_design.md` uyumlu `docs/kullanici_rehberi.html` güncelle.
9. **Faz 9 (Mekanik Kapılar — 0 Hata):**
   - `python .agent/skills/musgoku/scripts/check_design_contract.py --include-agent --strict`
   - `python .agent/skills/musgoku/scripts/check_design_slop.py --include-agent`
   - `python .agent/skills/musgoku/scripts/check_theme_contrast.py --include-agent`
   - Canlı DOM'da en yüksek etkili 10 kusuru düzelt ve raporla.

---

## 4. `/feature-architect` Devir Sözleşmesi (Handoff & UX Protection Shield)

`/feature-architect` onayı sonrasında inşa veya revize edilen her sayfada (Dashboard, Profil, Ayarlar, Stub/404 tamamlamaları) aşağıdaki 3 koruma kalkanı tavizsiz uygulanır ([`design-skills-enforcement.md`](../../rules/design-skills-enforcement.md) §2.4–§2.6):
1. **Tasarım Sistemi Sadakati & Yaşayan Yüzey Önceliği:** Projenin mevcut `DESIGN.md` token'ları, yüzey modu (Light/Dark) ve ikon/kart dili dışına çıkılmaz; rastgele hex kodları veya arka plan blur küreleri (`E11`) kesinlikle kullanılmaz.
2. **Mobil Ergonomi & Yatay Kaydırmasız Filtre Kuralı (`W3` / A.13):** Mobil ve dar ekranlarda kullanıcıların sağa kaydırması gerektiğini bilemeyeceği yatay kaydırmalı sekme veya filtre şeritleri (`overflow-x: auto; white-space: nowrap`) kesinlikle yasaktır. Filtre ve sekmeler mobilde `flex-wrap`, açılır çekmece (`bottom-sheet` / `popover`) veya segmentli yapılar olarak kurgulanır.
3. **4 Zorunlu UX Durumu (`W4`) & Modal Scroll Kilidi (`W5`):** Her ekran Geometry-Matched `.skeleton` yükleme durumu, aksiyon butonlu (`"İlk [Öğe] Ekle"`) Empty State, `Tekrar Dene / Retry` mekanizmalı Error State ve modallarda çift katmanlı arka plan scroll kilidi (`overscroll-contain` + body scroll lock) ile eksiksiz teslim edilir.
