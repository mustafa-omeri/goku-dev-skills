---
name: Mandatory Design Skills
description: Tasarım, UI/UX ve görsel yerleşim taleplerinde görev tipine göre birincil tasarım skill'ini, zanaat tabanını ve tek-sahip haritasını tanımlar.
sinif: OLCULEBILIR
gecerlilik: UI, CSS, tema, modal, görsel varlık ve tasarım mimarisi görevlerinde.
son_gozden_gecirme: 2026-12-15
kapi:
  - yigin: "Tasarım / sözleşme ve DESIGN.md uyumu"
    komut: "python .agent/skills/musgoku/scripts/check_design_contract.py"
  - yigin: "Tasarım / skill sahipliği"
    komut: "python .agent/skills/musgoku/scripts/check_design_skills.py"
  - yigin: "Tasarım / zanaat tabanı ve anti-slop"
    komut: "python .agent/skills/musgoku/scripts/check_design_slop.py"
  - yigin: "Tasarım / tema kontrastı ve WCAG uyumu"
    komut: "python .agent/skills/musgoku/scripts/check_theme_contrast.py"
---

# Tasarım Skilleri ve Tek-Sahip Sözleşmesi

> Detaylar (4 UX durumu, Skeleton 5 ilke, 3 cihaz ergonomisi, modal scroll kilidi, A.1–A.21 anti-pattern ve bileşen matrisi): [`references/rules/design-skills-details.md`](../references/rules/design-skills-details.md).

## 1. Birincil Skill Seçimi (Kapsam-Duyarlı Okuma)
Gereksiz yere 3 skill birden okuyup token yakma; görev tipine göre birincil skill'i aç (yalnız `/ui-polish` veya tam redesign'da gerekenler birlikte okunur):
1. `frontend-design` — web arayüzü, bileşen, tipografi, palet ve anti-slop (varsayılan)
2. `ui-ux-pro-max` — stil/palet/font/UX kuralı arama ve erişilebilirlik denetimi
3. `canvas-design` — ölçüsüz poster, afiş, manifesto ve tek kare statik görsel sanat

## 2. Temel Akış ve Zanaat Tabanı (Craft Floor)
1. **Tema & Küratörlü Palet:** `.agent/skills/ui-polish/references/themes.css` (16 kilitli tema), `style-theme-palettes.md`, `palette-catalog.md` ve `colors.csv` kullanılır; rastgele HEX uydurulmaz (`check_theme_contrast.py` WCAG AA `>= 4.5:1`). Brownfield projede çalışan yüzey modu miras alınır.
   - **Tek-Taraflı Seçim Yasağı:** Greenfield/Redesign/`/ui-polish` işlerinde **3 alternatif** yön (`Yön A/B/C`: esin kaynağı, kontrast, gerekçe + **Reddedilen Varsayılanlar**) sunulup onay alınmadan koda geçilmez.
2. **Tasarım Fiilleri & Makrolar:** `[DESIGN-REFRESH]`, `[UI-POLISH]`, `[BOLDER]`, `[QUIETER]`, `[DISTILL]`, `[HARDEN]`, `[CRITIQUE]`, `[CLARIFY]` fiilleri iş mantığını bozmadan cerrahi uygulanır (`references/rules/design-verbs-routing.md`).
3. **4 UX Durumu & Skeleton Screen UI:** Her ekran Loading (Zero-CLS gri kaset iskelet, tema token'lı `bg-muted`, ARIA `aria-busy`; spinner yalnız submit butonunda), Empty (ikon+CTA), Error (inline+Retry) ve Success (toast/optimistic) durumlarını eksiksiz karşılar.
4. **3 Cihaz & Çift Katmanlı Modal Kilidi:** Mobil `<768px` (Bottom Sheet + 44px dokunma), Tablet `768–1024px` (2 sütun/split-view), Masaüstü `>1024px`. Modal/sheet gövdesinde `overscroll-behavior: contain` (`check_design_slop.py` W5), backdrop'ta `touch-action: none` ve stack-safe body scroll lock uygulanır.
5. **Hard Refusals:** İç içe kart, gradyan metin, `border-l-4` şerit, emoji ikon (`E8`), inline hex (`E9`), veri yüklemede spinner (`A.15`), kilitsiz modal (`W5`), tek-kutu Auth (`E12`), Magic Link sekmesi (`E13`), açık zeminde koyu/neon modal başlığı (`E14`), gökkuşağı rozet (`E15`), reddedilen varsayılanlar (`E7`), kırık placeholder (`via.placeholder.com`) kabul edilmez.
6. **4 Yüzey Modu & Çift Bellek:** `Persuade` · `Operate` (tek Sans, hızlı geçiş) · `Read` (65–75ch) · `Experience`. `PRODUCT.md` (ürün gerçeği, CSS yok) ve `DESIGN.md` (görsel tokenlar) ayrı tutulur; planlarda `Before -> After` Wireframe / `--ui-preview` (`UI-PREVIEW-LOCK`) uygulanır.

## 3. Sahiplik haritası — her konunun tek sahibi vardır

Tasarım alanına giren 13+ skill'in sorumluluk sınırı şudur. **Bir konuyu iki skill sahiplenmez.**

| Konu | Sahip skill |
|------|-------------|
| Ölçüsüz görsel sanat (poster, manifesto, `.png`/`.pdf`), font seti | `canvas-design` |
| Estetik yönelim, AI-slop kaçınma, UI kodu disiplini | `frontend-design` |
| Stil / palet / UX / stack önerisi (aranabilir veri) | `ui-ux-pro-max` |
| Hazır renk-font paleti (artifact teması) | `theme-factory` |
| Token üretimi (primitive → semantic → component) | `design-system` |
| Token'ı Tailwind/shadcn tarafına bağlama, stil uygulaması | `ui-styling` |
| Marka içeriği (ton, görsel kimlik, mesaj, varlık) | `brand` |
| Doküman yazma süreci (PRD, spec, karar) | `doc-coauthoring` |
| Sunum **stratejisi, metni, düzeni** | `slides` |
| Sunum/slayt **üretimi** (HTML render + token denetimi) | `design-system` |
| Sabit px ölçülü banner / kapak / reklam görseli | `banner-design` |
| Logo & CIP **brief'i**, sosyal medya görseli akışı, yönlendirme | `design` |
| UI kart, profil, etkinlik mock görselleri (placeholder alternatifi) | `mock-asset-provider` |
| Kullanıcı onboarding ve ürün tanıtım turu (rehberli adımlar, coachmarks) | `onboarding-tour` |
| 45 tip editoryal mimari, veri modeli, sequence ve akış şemaları (HTML/SVG) | `diagram-design` |
| IDE benzeri uygulama arayüzü | `web-ide-ux-architect` (kapsam dışı ilan eder) |

**Kapsam dışı ilan edilen:** `web-ide-ux-architect`

## 4. Kapsam
Bu kural yalnız görsel ve yapısal tasarım işlerinde geçerlidir; tek metin veya mantık düzeltmesinde tüm tasarım skilleri okunmaz.

## Proje Bazlı Ek Kurallar

> Global kurallar projeler arası ortaktır; proje özelinde tasarım kuralı yalnız bu başlık altına eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
