# Tasarım Zanaat Tabanı, Yüzey Modları & Proje Belleği — Detay Referansı

> Bu dosya `.agent/rules/design-skills-enforcement.md` kuralının kapsamlı detay referansıdır; yalnızca ilgili bölümde derin rehber gerektiğinde okunur.

## 1. Tasarım Zanaat Tabanı ve Kesin Yasaklar (Craft Floor & Strict Anti-Patterns)

### A. Kesin Yasaklar (Hard Refusals)
1. **İç İçe Kart Yasağı:** Hiyerarşi düz zemin, negatif alan veya ince ton adımıyla sağlanır; kart içine kart konmaz.
2. **Başlık Üstü Süs Etiketi Yasağı:** `"FEATURE"`, `"WHY US"`, `"YENİ"` gibi kicker hapları yasaktır.
3. **Gradyan Metin Yasağı:** `bg-clip-text text-transparent` yasaktır; vurgu ağırlık/boyut/kontrastla yapılır.
4. **Kalın Kenar Çizgisi Yasağı:** `border-l-4` gibi >1px renkli dikey şeritler yasaktır.
5. **Sıfır-Blur Blok Gölgeler Yasağı:** Neobrutalism dışında `4px 4px 0` gölge yasaktır.
6. **Tek Elevation Kuralı:** Ya border ya gölge; ikisi birlikte "hayalet kart" hatasıdır (`rounded-xl`/`2xl`).
7. **Sistem Display Font Fallback Yasağı:** Impact/Arial Black yerine projeye özgü web fontu kullanılır.
8. **Emoji/Unicode İkon Yasağı (`E8`):** Buton/menü/kart ikonu olarak inline emoji yasaktır; Lucide/Heroicons gibi tek stil SVG kullanılır.
9. **Klişe Hero-Metrik & Sahte Sparkline Yasağı:** Boş ilerleme halkası ve uydurma metrik basılmaz.
10. **Refleks Modal Yasağı:** Akışı kesmeyen işlemlerde modal yerine inline açılma/çekmece kullanılır.
11. **Karalama SVG Yasağı:** `loose-sketch`/`doodle`/`feTurbulence` yasaktır.
12. **Hardcoded Renk Yasağı (`E9`):** Inline `style="color: #..."` yasaktır; token/Tailwind değişkeni kullanılır.
13. **Yatay Scroll Slop'u Yasağı (`W3`):** Navigasyon/filtre çubuğunda `overflow-x: auto; white-space: nowrap` yerine `flex-wrap` veya overflow menü kullanılır (geniş `table`/`pre` hariç).
14. **Çerçevesiz Kategori & Mağara Modalı Yasağı (`A.14`):** Modal içi gruplar çerçevelenir; genişlik `max-width: min(94vw, 780px)` ile sınırlandırılır.
15. **Veri Yüklemede Spinner Yasağı (`A.15`):** Sayfa/liste/kart/tablo yüklemede yalnız Skeleton Screen UI kullanılır; spinner yalnız `isSubmitting` butonunda.
16. **Scroll Bleed & Kilitsiz Modal Yasağı (`W5`):** Çift katmanlı koruma (`overscroll-behavior: contain` + programatik body scroll lock) zorunludur.
17. **Kozmetik Mikro-Rötuş, Tek-Kutu Auth & Uydurma Tema Yasağı (`E12`/`W6`/`E13`):**
    - Seçilen bileşen teması `get_component.py --verify <tema1,tema2>` ile doğrulanır.
    - Tam sayfa Auth/Login ekranlarında masaüstünde `max-w-[440px]` tek kutu yasaktır; 2 sütunlu Split-Hero veya 50%/50% Sliding-Hero (`E12`) uygulanır.
    - Auth vitrininde düz koyu kutu (`W6`) veya Picsum yasaktır; `image-generator` veya `generate_auth_hero.py` ile `public/assets/auth/hero.jpg` üretilir.
    - Uydurma Magic Link sekmesi (`E13`) yasaktır.
18. **Korsan Koyu/Neon Modal Başlığı Yasağı (`E14`):** Açık zeminli projede modallara `bg-slate-900` / neon gradyanlı başlık konmaz.
19. **Gökkuşağı Rozet Karnavalı Yasağı (`E15`):** Tek bileşende 4+ kromatik Tailwind renk ailesi dağıtılmaz.
20. **Semantik Token İhlali (`E16`):** Ham `bg-slate-950/60` yerine `bg-surface-inset`, `bg-muted`, `border-border` kullanılır.
21. **DESIGN.md Reddedilen Varsayılanlar (`E7`):** `DESIGN.md`'de reddedilen palet/şablon koda sokulmaz.

### B. Zorunlu Zanaat Kontrolleri
- **Kontrast:** Gövde ≥ 4.5:1, büyük metin ≥ 3:1 (`check_theme_contrast.py`).
- **Ritim & Tipografi:** `mt > mb`; gövde 65–75ch; `tabular-nums` (`W1`); `::selection`, `caret-color`, `focus-visible` temalandırılır.
- **Kural A (Tam Etkileşim):** Boş handler, `href="#"` veya sahte başarı bildirimi teslim edilmez.
- **Kural B.9 (Ölçeklenebilir Eylem Grupları):** Native `<select>` dropdown yerine `panel-only` veya `preview-and-panel` (`... (+K)`) + alttan açılan eşit boyutlu kart hub'ı (`grid-template-columns: repeat(auto-fill, minmax(260px, 1fr))`), `ESC` ile odak iadesi.
- **Kural B.10 (Çerçeveli Modal İzolasyonu):** `max-width: min(94vw, 780px)`, `max-height: min(80vh, 680px)`, `repeat(2, 1fr)` simetrik grid.
- **Kural C & D (Responsive & Tarayıcı Kanıtı):** `minmax(min(100%, 320px), 1fr)`, ≥ 44×44px dokunma hedefi, `chrome-devtools-mcp` ile 0px taşma kanıtı.

### C. Hazır Bileşen & Palet CLI
- `python .agent/skills/frontend-design/scripts/get_component.py --list`
- `python .agent/skills/frontend-design/scripts/get_palette.py --style-themes`
- `python .agent/skills/ui-ux-pro-max/scripts/search.py "<query>"`

---

## 2. Dört Yüzey Modu (`Persuade`, `Operate`, `Read`, `Experience`)

| Mod | Tipik Ekran | Tipografi & Renk | Hareket & Yoğunluk |
|---|---|---|---|
| `Persuade` | Landing, fiyatlandırma | Display/body font eşleşmesi, yüksek kontrast | Tek authored giriş, cömert negatif alan |
| `Operate` | Dashboard, ayarlar, tablo, form | **Tek Sans ailesi**, süs fontu yok, semantik token | 150–250ms hızlı geçiş, yavaş fade-in YASAK, yoğun düzen |
| `Read` | Doküman, blog, yardım | 65–75ch, net `h1-h6` | Statik zemin, sticky TOC |
| `Experience` | Portfolyo, galeri | Minimal/nötr tipografi | İmersif akıcı geçiş |

---

## 3. Çift Katmanlı Proje Belleği (`PRODUCT.md` vs `DESIGN.md`) & `--ui-preview`

- **`PRODUCT.md`:** Ürün gerçeği (kitle, amaç, kısıtlar, WCAG 2.1 AA). CSS/HEX/Tailwind sınıfı YASAK.
- **`DESIGN.md`:** Görsel dünya & token sözleşmesi. Brownfield projelerde yoksa önce `mode: baseline` çıkarılır (`/ui-polish` çağrısı istisnadır).
- **Ön-Tasarım Seviyeleri:**
  - Tier 1 (Varsayılan): Plan içinde ASCII `Before -> After` wireframe + 4 UX durumu.
  - Tier 2: 2+ ekran geçişinde User Flow (`diagram-design` / Mermaid).
  - Tier 3 (`--ui-preview` / `--ui-ux`): Gerçek ekran kodu + `DESIGN.md` tokenlarıyla `docs/plans/wireframes/` altında etkileşimli önizleme ve `UI-PREVIEW-LOCK` kilidi.


---

## 4. Detay Referansları (4 UX Durumu, Skeleton 5 İlke, 3 Cihaz, Modal Scroll Kilidi & Bileşen Matrisi)

### 4.1 4 UX Durumu & Skeleton Screen 5 Mimari İlke
1. **Loading:** Gri tonlu kaset/wireframe iskelet ekran zorunlu; spinner yalnız form submit (`isSubmitting` buton içi) alanında.
   - Kaset sadakati (avatar/başlık/satır oranları), Zero-CLS (`min-h-*`/grid eşleşmesi), tema token'ı (`bg-muted` / `hsl(var(--muted))` — ham hex yasak), hafif animasyon (`animate-pulse` + `motion-reduce:animate-none`), ARIA (`aria-busy="true"`, `aria-live="polite"`, `sr-only`, görsel şekillerde `aria-hidden="true"`).
2. **Empty State:** İkon + net başlık + açıklama + birincil CTA.
3. **Error State:** Kullanıcı dilinde inline mesaj + sebep + "Yeniden Dene" (Retry).
4. **Success / Feedback:** Toast / onay / optimistic UI.

### 4.2 3 Cihaz Ergonomisi & Adaptif Modal Scroll Kilidi
- **Mobil (`<768px`):** Başparmak bölgesi, `min-h-[44px] min-w-[44px]`, yatay chip, kart görünümü, modal yerine alttan gelen **Bottom Sheet** (`fixed inset-x-0 bottom-0 rounded-t-2xl max-h-[90dvh]` + drag handle + kapatma butonu + `pb-safe`).
- **Tablet (`768–1024px`):** 2 sütun / split-view, rail sidebar, hover'a bağımlı menü yasak.
- **Masaüstü (`>1024px`):** Tam sidebar, 3-4 kolon, klavye kısayolları, ortalanmış dialog (`max-w-lg rounded-2xl`).
- **Çift Katmanlı Scroll Kilidi:** Kaydırılabilir gövdede `overscroll-behavior: contain` (`overscroll-contain`), backdrop'ta `touch-action: none`, programatik `overflow: hidden` + `scrollbar-gutter: stable` + stack-safe cleanup (`useBodyScrollLock`).

### 4.3 Gerçekçi Mock Görsel Önceliği
1. `.agent/config/assets.json` (proje varlıkları) → 2. RandomUser / DiceBear / Picsum seed / DummyJSON → 3. `fetch_assets.py` yerel önbellek (`public/mock-assets/`) veya `image-generator`. `via.placeholder.com` ve boş gri kutular yasaktır.

### 4.4 Bileşen-Skill Orkestrasyon Matrisi
- Estetik manifesto: `canvas-design` · Fontlar: `canvas-design` + `ui-ux-pro-max` · Token: `design-system` + `ui-polish` (`themes.css`)
- Navbar/Sidebar/Cards/Logins/Footers/Dashboard/Accordion/Parallax: `frontend-design` (`component-themes/`, `dashboard-theme/`) + `ui-styling`
- İkonografi (`icons.csv`), GSAP/Motion (`gsap_init.py`), 3D/WebGL, Form UX: `ui-ux-pro-max`
- Tailwind/shadcn: `ui-styling` · Mock görsel: `mock-asset-provider` · Banner/OG: `banner-design` · Ürün turu: `onboarding-tour` · Logo/CIP: `design` · Sunum: `slides` + `design-system` · IDE UI: `web-ide-ux-architect` · React perf: `react-best-practices` · i18n: `i18n-localization` · Kullanıcı rehberi: `ui-polish`.
