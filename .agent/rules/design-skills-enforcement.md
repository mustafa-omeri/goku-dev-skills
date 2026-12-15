---
name: Mandatory Design Skills
description: Tasarım, UI/UX ve görsel yerleşim taleplerinde canvas-design, frontend-design ve ui-ux-pro-max skillerinin birlikte okunmasını zorunlu kılar; ayrıca 13 skill'in sahiplik (tek sahip) haritasını tanımlar.
sinif: OLCULEBILIR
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

# ⛔ Zorunlu Tasarım Skilleri

## 1. Birincil Skill Seçimi (Kapsam-Duyarlı Okuma)

Tasarım, UI/UX, CSS veya bileşen taleplerinde **gereksiz yere 3 skill birden okuyup token yakma**; görev tipine göre **yalnız birincil skill** açılır (yalnız `/ui-polish` veya sıfırdan tam redesign'da gerekenler birlikte okunur):

1. `frontend-design` — web arayüzü, bileşen, tipografi, palet ve AI-slop önleme (varsayılan birincil)
2. `ui-ux-pro-max` — stil/palet/font/UX kuralı arama ve erişilebilirlik denetimi
3. `canvas-design` — ölçüsüz poster, afiş, manifesto ve tek kare statik görsel sanat

## 2. Zorunlu akış

1. Kodlamadan önce görev tipine uygun birincil skill'i oku; generic şablon yerine ferah, hiyerarşik görsel dil uygula ve yanıt başında aktif skill/MCP'yi belirt.
2. **Master Design Orchestration (`/ui-polish`):** Baş Tasarım Mühendisi olarak kod öncesi 6 satırlık *Execution Receipt* bas (`Archetype`, `Selected Locked Theme`, `Component Themes`, `Invoked Skills`, `375px Mobile`, `Top 10 Flaws`).
3. **16 Kilitli Tema & Living Surface Supremacy:** `.agent/skills/ui-polish/references/themes.css` değişkenlerini kullan; brownfield projede çalışan ana yüzey modunu (Light/Dark) ve kart dilini miras al, keyfi koyu/neon slop dayatma.
   - **Küratörlü Renk Havuzu & `style-theme-palettes.md`:** Rastgele HEX uydurma; `themes.css`, `style-theme-palettes.md`, `palette-catalog.md` ve `colors.csv` üzerinden türet, `check_theme_contrast.py` ile WCAG AA (`>= 4.5:1`) doğrula.
   - **⛔ Tek-Taraflı Seçim Yasağı:** Greenfield/Redesign/`/ui-polish` işlerinde F1 → F2 **3 alternatif** yön (`Yön A/B/C`: esin kaynağı, kontrast, gerekçe + **Reddedilen Varsayılanlar**) sunup kullanıcı onayı almadan koda geçme.
4. **Standart Kullanıcı Rehberi:** `docs/kullanici_rehberi.html`, `.agent/templates/rehber_design.md` spesifikasyonuna sadık kalır.

## 2.1 Prompt Makroları ve Tasarım Fiilleri (`[DESIGN-REFRESH]`, `[UI-POLISH]`, `[BOLDER]`, `[QUIETER]`, `[DISTILL]`, `[HARDEN]`)

Kullanıcının her seferinde uzun ve detaylı tasarım/UX prompt'ları yazmasını önlemek için standart kısayol etiketleri ve 24 Tasarım Fiili (Design Verbs) makroları tanımlıdır:

- **Genel Yenileme Etiketleri:** `[DESIGN-REFRESH]`, `[UI-POLISH]`, `[DASHBOARD-POLISH]`, `[UX-POLISH]`, `[RESPONSIVE-POLISH]`
- **Tasarım Fiil Makroları (Design Verbs):** `[POLISH]`, `[BOLDER]`, `[QUIETER]`, `[DISTILL]`, `[HARDEN]`, `[CRITIQUE]`, `[AUDIT]`, `[SHAPE]`, `[TYPESET]`, `[COLORIZE]`, `[LAYOUT]`, `[DELIGHT]`, `[CLARIFY]`, `[ADAPT]`, `[ONBOARD]`, `[OPTIMIZE]`
- **Kısa Tetikleyiciler:** `"UI polish"`, `"tasarımı düzelt"`, `"daha cesur yap"`, `"sakinleştir"`, `"sadeleştir"`, `"sağlamlaştır"`, `"tasarımı eleştir"`, `"tipografiyi düzelt"`, `"renklendir"`, `"metinleri netleştir"`, `"responsive yap"`, `"tur ekle"`

### Fiil İcra Semantiği ve Davranış İlkeleri (Verb Execution Semantics)
Ajan, bu makro veya tetikleyicilerden birini aldığında şu davranış sınırlarına harfiyen uyar:
1. **`bolder` (Güçlendir):** Yalnızca hedef bileşeni güçlendirir; komşu elemanları veya sayfa sistemini bozmaz. Mevcut tasarım sisteminin tipografi ölçeğini ve motiflerini sonuna kadar kullanır; yeni renk veya font uydurmaz.
2. **`quieter` (Sakinleştir):** Fazla bağıran öğelerin doygunluğunu (%70–85) ve kontrastını düşürür; görsel gürültüyü arındırır. Ancak asla generic gri-beyaz şablona düşmez (dinginlik = zanaat inceliği).
3. **`distill` (Özüne İndir):** Süs kutularını, iç içe çerçeveleri ve anlamsız dekorasyonları ayıklar; tasarımı salt işlevsel özüne ve negatif alana kavuşturur.
4. **`harden` (Sağlamlaştır):** Bileşenin tüm 4 UX durumunu (Skeleton Loading, Empty State, Inline Error + Retry, Feedback Toast), klavye erişilebilirliğini ve taşma güvenliğini eksiksiz bağlar.
5. **`clarify` (Netleştir):** UX metinlerini ve buton etiketlerini eyleme dayalı ("Kaydet", "Projeyi Yayınla") ve doğrudan kullanıcı diline çevirir.
6. **`critique` (Eleştir):** Arayüzü Zanaat Tabanı (Craft Floor) ve Yüzey Modu (Surface Mode) açısından inceler, P0/P1/P2 öncelikli aksiyon listesi sunar.

Ajan, belirtilen ekranlarda iş mantığını (logic), state yönetimini ve API veri akışını bozmadan cerrahi refactoring yapar; gözle doğrulama adımlarını `docs/KULLANICI_TEST_REHBERI.md` dosyasına ekler.

## 2.2 Zorunlu 4 UX Durumu Sözleşmesi (The 4 UI/UX States Matrix)

Hiçbir sayfa, form, tablo veya arayüz bileşeni yalnızca "başarılı veri var" haliyle teslim edilemez. Her bileşen şu 4 UX durumunu eksiksiz karşılamak zorundadır:

1. **Loading State (Yüklenme Durumu):**
   - **İskelet Ekranlar (Skeleton screens UI) KESİNTİSİZ ZORUNLUDUR:** Bir web sitesinde veya mobil uygulamada içerikler sunucudan yüklenirken gerçek verilerin yerine gösterilen, sayfanın genel yerleşimini (wireframe/kaset yapısını) taklit eden gri tonlu görsel taslakların (Skeleton screens) sunulması zorunludur. AI ajanları bu kuralı ASLA ATLAYAMAZ.
   - **Spinner Kullanım Sınırı:** Dönen yükleme göstergesi (Spinner), YALNIZCA buton içi form gönderimlerinde (`isSubmitting` durumunda `disabled` buton yanında) veya mikro aksiyon rozetlerinde kullanılabilir. Sayfa, kart listesi, tablo, panel, modal içeriği veya asenkron veri yüklenen hiçbir alanda spinner veya boş beyaz ekran KULLANILAMAZ.
2. **Empty State (Boş Durum):**
   - Henüz veri/kayıt yokken veya filtre sonucu boş döndüğünde donuk/beyaz ekran bırakılamaz.
   - Amaca uygun açıklayıcı ikon + net başlık + yönlendirici açıklama + birincil aksiyon CTA butonu (*"İlk Projeni Ekle"*, *"Filtreleri Temizle"*).
3. **Error State (Hata Durumu):**
   - Genel/kriptik hata kodları yerine; kullanıcı diliyle yazılmış inline hata mesajı, problemin net sebebi ve doğrudan çözüm sunan *"Yeniden Dene"* (Retry) aksiyonu.
4. **Action Feedback & Success (Teyit ve Başarı):**
   - Kullanıcının gerçekleştirdiği her kritik aksiyon (ekleme, silme, güncelleme) anında geri bildirim üretmelidir: net Toast bildirimi, animasyonlu onay veya listenin anında güncellenmesi (optimistic UI).

## 2.2.1 Zorunlu İskelet Ekran (Skeleton Screen UI) ve Kaset Yapısı Sözleşmesi (Mandatory Skeleton Screen Contract)

> 💡 **Temel İlke & Tanım:**  
> *"Skeleton screens UI (İskelet ekranlar), bir web sitesinde veya mobil uygulamada içerikler sunucudan yüklenirken gerçek verilerin yerine gösterilen, sayfanın genel yerleşimini (wireframe/kaset yapısını) taklit eden gri tonlu görsel taslaklardır."*  
> Bu kural kesinlikle uygulanan bir sistem anayasasıdır; **AI ajanları bu kuralı hiçbir koşulda atlayamaz.**

Bir bileşen veya sayfa için Skeleton screen tasarlanırken şu 5 mimari gereksinim eksiksiz sağlanmalıdır:

1. **Kaset / Wireframe Sadakati (Cassette Wireframe Fidelity):**
   - İskelet ekran, rastgele tek bir dev gri kutu veya generic dikdörtgen olamaz.
   - Nihai verinin yerleşeceği arayüzün kaset yapısını (avatar daireleri `rounded-full`, başlık çubukları, çok satırlı metinlerde değişken genişlikler örn. %100 - %85 - %60, kart çerçeveleri, buton şekilleri, tablo kolonları ve satırları) birebir taklit etmelidir.
2. **Sıfır Düzen Kayması (Zero Cumulative Layout Shift - Zero CLS):**
   - Gerçek veri API veya sunucudan gelip render edildiğinde sayfa elemanlarının sıçramaması veya aşağı/sağa kaymaması esastır.
   - İskelet elemanlarının yükseklikleri (`min-h-*`), genişlikleri, grid kolonları ve boşlukları (`gap-*`, `p-*`, `m-*`), yüklenecek nihai içerikle piksel ve oran seviyesinde tam eşleşmelidir.
3. **Zanaat Renk Standartları (Theme-Aware Semantic Tokens):**
   - İskelet renkleri sabit ham hex (`#cccccc`, `#e0e0e0`, `#333333`) OLAMAZ.
   - Daima projenin tasarım sistemi ve tema token'larını kullanmalıdır: `bg-muted` (Tailwind/shadcn), `bg-neutral-200 dark:bg-neutral-800` veya CSS değişkeni `hsl(var(--muted))`.
   - Açık modda yumuşak açık gri, koyu modda ise gözü yormayan derin mat yüzey tonlarında olmalıdır.
4. **Animasyon ve Hareket Zanaatı (Subtle Motion & a11y):**
   - İskelet yüzeylerine yumuşak bir nefes alma efekti (`animate-pulse`) veya hafif gradyan parıltısı (shimmer sweep) uygulanmalıdır.
   - Göz yoran, hızlı veya flaş patlaması yapan sert animasyonlar KESİNLİKLE YASAKTIR.
   - Erişilebilirlik kapsamında `motion-reduce:animate-none` kuralı desteklenmeli; kullanıcının hareket azaltma tercihinde nabız durdurulup statik kaset gösterilmelidir.
5. **Erişilebilirlik ve ARIA Sözleşmesi (Accessible Loading Attributes):**
   - İskelet kapsayıcısında ekran okuyucular için `aria-busy="true"` ve `aria-live="polite"` özellikleri tanımlanmalıdır.
   - Ekran okuyucu kullanıcıları için gizli metin (`<span className="sr-only">İçerik yükleniyor...</span>` veya `aria-label="Yükleniyor"`) bulunmalıdır.
   - İskeletin görsel sahte şekillerine (çizgiler, daireler) yardımcı teknolojilerin takılmaması için `aria-hidden="true"` verilmelidir.


## 2.3 Üç Katmanlı Çözünürlük & Cihaz Ergonomisi Sözleşmesi (Responsive Viewport Contract)

⛔ **Tek Boyutlu Büzüştürme Yasağı:** Responsive tasarım yalnızca masaüstü grid'ini dar ekranda `grid-cols-1` ile alt alta dizmek değildir. Kullanıcı her çözünürlüğü ayrı ayrı belirtmek zorunda kalmamalıdır. Ajan, her arayüzü şu 3 farklı ergonomik modda **varsayılan refleks** olarak tasarlamak zorundadır:

| Viewport | Genişlik | Ergonomik Rol & Davranış Standardı |
|---|---|---|
| **Mobil** | `< 768px` | **Başparmak Ergonomisi (Thumb Zone):** Tek sütun akış; kritik aksiyonlar ve navigasyon ekranın alt kısmında (`Bottom Navigation` / `Bottom Action Bar`); minimum 44×44px dokunma hedefleri (`min-h-[44px] min-w-[44px]`); yatay kaydırılabilir hap etiketler (`horizontal scroll chips`); geniş veri tabloları yerine kart listesi (card-based view). |
| **Tablet** | `768px – 1024px` | **Dengeli İki Sütun & Split-View:** Ne mobildeki gibi dar tek sütuna sıkışmalı ne de masaüstü gibi aşırı yayılmalıdır. İki sütunlu dengeli grid; sol tarafta liste sağ tarafta detay gösteren `Split-View`; katlanabilir/daraltılmış ikon çubuğu (rail sidebar); dokunmatik ekran önceliği (fare hover'ına bağımlı menü ve aksiyonlar KESİNLİKLE yasak). |
| **Masaüstü** | `> 1024px` | **Zengin Bilgi Yoğunluğu (Dense Layout):** Tam açık sol kenar çubuğu (sidebar); çok sütunlu zengin ızgara (3-4 kolon); detaylı veri tabloları ve filtre barları; klavye kısayolları ve hover mikro etkileşimleri. |

## 2.4 Adaptif Modal, Dialog & Popup Standartları (Adaptive Modal / Bottom-Sheet Pattern)

Popup ve modallar sayfanın en kritik etkileşim noktalarıdır. Bir modal teslim edilirken şu 3 ilke zorunludur:

1. **Tasarım Bütünlüğü ve Token Uyumu:**
   - Açılan her modal, popup veya popover; uygulamanın genel renk paletini, border-radius ritmini (`rounded-2xl` vb.), tipografi hiyerarşisini ve backdrop-blur (`backdrop-blur-sm bg-black/50`) stilini birebir miras almalıdır. Yabancı/harici kütüphanelerin varsayılan generic stilleri kabul edilemez.
2. **Adaptif Form Faktörü (Masaüstü Dialog ↔ Mobil Bottom Sheet):**
   - **Masaüstünde (`≥ 768px`):** Ortalanmış, odaklanmış Modal Dialog (`max-w-lg mx-auto rounded-2xl shadow-2xl`).
   - **Mobilde (`< 768px`):** Ortalanmış minik modal YASAKTIR. Otomatik olarak ekranın altından yükselen **Bottom Sheet (Drawer)** veya **Full-screen Sheet**'e dönüşmelidir (`fixed inset-x-0 bottom-0 rounded-t-2xl max-h-[90dvh]`). Kullanıcının başparmağıyla aşağı çekip kapatabileceği görsel tutamaç (`drag handle`) ve belirgin kapatma butonu zorunludur.
3. **Kaydırma, Klavye ve Taşma Güvenliği:**
   - **Scroll Koruması:** `max-h-[85dvh] overflow-y-auto` ve `overscroll-contain` zorunludur; modal açıldığında arka plan kaydırması (`body scroll lock`) kilitlenmelidir (bkz. §2.4.1).

### 2.4.1 Çift Katmanlı Arka Plan Scroll Kilidi ve Sızıntı Önleme Sözleşmesi (Dual-Layer Body Scroll Lock & Anti-Scroll-Chaining Contract)

Popup, modal, sheet, drawer veya lightbox gibi overlay katmanları açıldığında farenin tekerlek veya dokunmatik kaydırmasının arkadaki ana sayfayı da kaydırması (**scroll chaining** / **background scroll bleed**) kabul edilemez bir zanaat kusurudur. Her popup/modal uygulamasında aşağıdaki çift katmanlı koruma tavizsiz uygulanır:

1. **CSS Scroll İzolasyon Katmanı (Overscroll Containment):**
   - Açılan her modal, popup veya drawer konteynerinin kaydırılabilir gövdesinde (`overflow-y: auto`) CSS `overscroll-behavior: contain;` (Tailwind: `overscroll-contain`) bulunması **KESİNLİKLE ZORUNLUDUR**. Bu kural `check_design_slop.py` (W5 - `unlocked-modal-scroll`) kapısıyla mekanik olarak denetlenir.
   - Modal backdrop / overlay üzerinde `overscroll-behavior: contain;` ve dokunmatik sızıntıları önlemek için `touch-action: none;` zorunludur.

2. **Programatik DOM Body Scroll Kilidi (Body Scroll Lock):**
   - Modal veya popup açıldığında (mount veya `isOpen === true`) sayfanın ana gövdesi kilitlenmelidir (`document.documentElement.style.overflow = 'hidden'` veya `document.body.style.overflow = 'hidden'`).
   - **Gutter Zıplaması Koruması (Anti-Layout-Shift):** Kaydırma çubuğu gizlendiğinde sayfa içeriğinin 15px sağa zıplamasını (layout shift) önlemek için ya `scrollbar-gutter: stable;` kullanılmalı ya da scrollbar genişliği kadar `body`'ye `padding-right` kompanzasyonu verilmelidir.
   - **Stack ve Temizlik Güvenliği (Cleanup & Stack-Safe):** Modal kapandığında veya unmount olduğunda önceki stiller temizlenmeli; iç içe birden fazla modal açıldığında en dıştaki son modal kapanana kadar kilit sürdürülmelidir (`useBodyScrollLock` referans kancası).
   - **Mobil Klavye Koruması:** Mobilde form inputuna tıklandığında sanal klavye açıldığında input alanının klavyenin altında kalmaması için safe-area padding (`pb-safe`, `pb-6`) ve dinamik viewport yüksekliği (`dvh`) kullanılmalıdır.

## 2.5 Gerçekçi Mock Veri ve Görsel Varlık Sözleşmesi (Realistic Mock Visuals Contract)

Arayüz bileşenlerinde (kartlar, kullanıcı profilleri, listeler, ürün ızgaraları, etkinlik/event takvimleri vb.) kullanıcı deneyimini ve görsel hiyerarşiyi bozacak donuk, gri boş kutular veya kırık harici placeholder servisleri (`via.placeholder.com` vb.) kullanılması **YASAKTIR**.

Ajan, görsel içeren her UI bileşeninde şu öncelik sırasını (fallback cascade) izlemek zorundadır:

1. **Öncelik 1 — Proje Varlıkları / Config (`.agent/config/assets.json`):**
   - Projede `.agent/config/assets.json` tanımlıysa ve yerel klasör veya GitHub deposu belirtilmişse varlıklar oradan çekilir.
2. **Öncelik 2 — Sıfır-Ayar Tematik Public Endpoint'ler (Deterministik & CORS-Free):**
   - Config yoksa veya ek varlık gerekiyorsa `mock-asset-provider` kataloğundaki kırılmayan servisler kullanılır:
     * **İnsan / Profil / Avatar:** RandomUser API (`https://randomuser.me/api/portraits/{women|men}/{id}.jpg`) veya DiceBear (`https://api.dicebear.com/7.x/...`).
     * **Etkinlik / Organizasyon / Zaman:** Deterministik seed ile Picsum (`https://picsum.photos/seed/{event-slug}/800/600`).
     * **E-Ticaret / Ürün:** DummyJSON veya Picsum ürün görselleri.
3. **Öncelik 3 — Yerel İndirme ve Kalıcı Ön Bellekleme (Local Caching):**
   - Çevrimdışı çalışabilirlik ve kırılma riskine karşı ajan, görselleri `python .agent/skills/mock-asset-provider/scripts/fetch_assets.py` ile projenin `public/mock-assets/` dizinine yerel olarak indirebilir veya Antigravity `image-generator` subagent'ı ile özgün üretebilir.

## 2.6 Tasarım Zanaat Tabanı ve Kesin Yasaklar (Craft Floor)

> Tam anti-pattern listesi (A.1–A.21), B.1–B.11 zanaat kontrolleri ve hazır CLI komutları için: [`.agent/references/rules/design-skills-details.md`](../references/rules/design-skills-details.md)

- **Hard Refusals:** İç içe kart, eyebrow kicker, gradyan metin, `border-l-4` şerit, sıfır-blur gölge, emoji ikon (`E8`), hardcoded inline hex (`E9`), yatay scroll slop (`W3`), mağara modalı (`A.14`), veri yüklemede spinner (`A.15`), kilitsiz modal (`W5`), tek-kutu Auth (`E12`), Magic Link sekmesi (`E13`), açık zeminde koyu/neon modal başlığı (`E14`), gökkuşağı rozet (`E15`), ham koyu sınıf (`E16`), reddedilen varsayılanlar (`E7`) yasaktır.
- **Zorunlu Kontroller:** WCAG AA kontrast (`check_theme_contrast.py`), `tabular-nums` (`W1`), gerçek tarayıcı kanıtı (`chrome-devtools-mcp`), native `<select>` yerine `panel-only`/`preview-and-panel` kart hub'ı (`B.9`), çerçeveli simetrik modal (`B.10`).
- **Hazır Bileşen & Palet Önceliği:** Ezbere CSS üretme; önce `get_component.py --list`, `get_palette.py --style-themes`, `ui-ux-pro-max/scripts/search.py` tara.

## 2.7 Dört Yüzey Modu (`Persuade`, `Operate`, `Read`, `Experience`)

Her ekranın yüzey modunu belirle (detay tablosu: `design-skills-details.md` §2):
- **`Persuade`** (Landing/Pazarlama): Display+body font, yüksek kontrast, tek authored giriş.
- **`Operate`** (Dashboard/Ayar/Form/Editör): **Tek Sans ailesi**, 150–250ms hızlı geçiş, yoğun düzen; süs fontu ve yavaş fade-in YASAK.
- **`Read`** (Doküman/Blog): 65–75ch satır genişliği, net `h1-h6`, statik zemin.
- **`Experience`** (Galeri/Portfolyo): Geri planda tipografi, imersif geçiş.

## 2.8 Çift Katmanlı Proje Belleği (`PRODUCT.md` vs `DESIGN.md`) & `--ui-preview`

- **`PRODUCT.md`:** Ürün gerçeği (kitle, amaç, kısıtlar, WCAG 2.1 AA); CSS/HEX/Tailwind sınıfı YASAK. Redesign'da dahi dokunulmaz.
- **`DESIGN.md`:** Görsel dünya & token sözleşmesi. Brownfield projede yoksa rutin oturumda tasarıma dokunulmaz, önce `mode: baseline` çıkarılır (`/ui-polish` istisnadır).
- **Ön-Tasarım (`UI-WIREFRAME` / `--ui-preview`):** Tier 1 plan içi ASCII `Before -> After` wireframe + 4 UX durumu; Tier 2 User Flow; Tier 3 (`--ui-preview` / `--ui-ux`) gerçek ekran kodu + `DESIGN.md` tokenlarıyla etkileşimli önizleme ve `UI-PREVIEW-LOCK` 1:1 sadakat kilidi (`archive_plan.py` `[UI-WIREFRAME-MISSING]` denetler).

<!-- detaylar: .agent/references/rules/design-skills-details.md §3 -->

## 3. Sahiplik haritası — her konunun tek sahibi vardır

Tasarım alanına giren 13 skill'in sorumluluk sınırı şudur. **Bir konuyu iki
skill sahiplenmez.** Çakışma şüphesinde bu tabloya bak ve doğru olanı aç.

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

**Tipik hatalar ve doğrusu:**

- Sunum isteği → içerik için `slides`, render için `design-system`. İkisini birden
  "sahip" gösterme.
- "Poster yap" → `canvas-design`; "web hero banner yap" → `banner-design`
  (ölçüsüz sanat ≠ sabit px reklam).
- Palet sorusu → hazır tema `theme-factory`, ürüne özel palet `ui-ux-pro-max`,
  token `design-system`. Üçü farklı iş yapar.
- Marka dokümanı → içerik `brand`, yazma süreci `doc-coauthoring`.

### 3.1 Bileşen, Arayüz Katmanı ve Skill Sorumluluk Haritası (Component-to-Skill Orchestration Matrix)

Arayüz geliştirme ve parlatma süreçlerinde her bileşenin sahibi tek bir skill'dir:
- **Estetik Vizyon & Kuzey Yıldızı:** `canvas-design` (1 paragraflık tasarım felsefesi / manifestosu).
- **Fontlar & Tipografi Çiftleri:** `canvas-design` (`canvas-fonts/` 29 küratörlü aile) + `ui-ux-pro-max` (`typography.csv` 74 font eşleşmesi, `google-fonts.csv`).
- **3-Tier Token Mimarisi:** `design-system` (`generate-tokens.cjs`, `tokens.json`) + `ui-polish` (`themes.css` 16 kilitli tema).
- **Header & Navbar:** `frontend-design` (`component-themes/navbars/floating-pill-marker-navbar`, `component-themes/menus/adaptive-overflow-card-hub`).
- **Sidebar & Navigasyon Shell:** `frontend-design` (`component-themes/sidebars/` 8 hazır tema) + `ui-styling` (mobilde Bottom Navigation Bar + Drawer).
- **İskelet Ekranlar (Skeleton UI):** `ui-polish` (`themes.css` `.skeleton` shimmer motoru) + `design-system` (`states-and-variants.md` kaset yapısı).
- **Kartlar, Metrikler & Listeler:** `frontend-design` (`component-themes/cards/` 10 hazır tema) + `ui-ux-pro-max` (sağa hizalı `tabular-nums`).
- **Giriş / Login Ekranları:** `frontend-design` (`component-themes/logins/` 16 hazır tema).
- **Footer & Alt Bar:** `frontend-design` (`component-themes/footers/` 15 hazır tema).
- **Dashboard Mimari Yerleşimi:** `frontend-design` (`dashboard-theme/` 18 referans mimari şablon).
- **Akordeon & Parallaks:** `frontend-design` (`component-themes/accordions/`, `component-themes/parallax/`).
- **İkonografi:** `ui-ux-pro-max` (`icons.csv` 105 Phosphor/Lucide SVG ikon standardı; ham emoji yasaktır).
- **Hareket, Geçişler, GSAP & ScrollSmoother:** `ui-ux-pro-max` (`emil-kowalski-motion-playbook.md`, `gsap-integration-guide.md` + `motion.csv` 19 GSAP önayarı, `gsap_init.py`).
- **3D / WebGL Standartları:** `ui-ux-pro-max` (`three-r3f-performance-rubric.md`).
- **Form UX & Girdi Doğrulama:** `ui-ux-pro-max` (`ux-guidelines.csv` inline validation ve tek dominant CTA).
- **Tailwind & shadcn/ui Kod Katmanı:** `ui-styling` (`shadcn_add.py`, `tailwind_config_gen.py`, `base-ui-tailwind-v4.md`).
- **Gerçekçi Mock Varlıklar:** `mock-asset-provider` (`fetch_assets.py`) + `frontend-design` (`assets.mjs` kültürel açık arşiv).
- **Banner & Sosyal Kapaklar:** `banner-design` (Hero banner ve OG görselleri güvenli alan kuralları).
- **Rehberli Ürün Turu & Coachmark'lar:** `onboarding-tour` (`scaffold_tour.py` Driver.js / Joyride).
- **Logo & Kurumsal Kimlik:** `design` (`logo-design.md`, `cip-style-guide.md`).
- **Sunum / Slayt Stratejisi & Üretimi:** `slides` + `design-system` (`generate-slide.py`).
- **IDE Benzeri Paneller & Editör UX:** `web-ide-ux-architect` (Split pane, Command Palette Ctrl+K).
- **React Performans & Re-render Koruması:** `react-best-practices` (`state-and-routing-antipatterns.md`, Zustand `useShallow`).
- **Çok Dilli Arayüz & Çeviri Denetimi:** `i18n-localization` (`i18n_checker.py`).
- **Standart Kullanıcı Rehberi:** `ui-polish` (`rehber_design.md` -> `kullanici_rehberi.html`).

## 4. Kapsam

Bu kural yalnız **görsel ve yapısal** tasarım işlerinde geçerlidir.
Yalnız renk değişikliği, tek bir metin düzeltmesi veya logik hatası için
üç skill'in tamamını okumak gerekmez — bu durumda hangisinin devrede olduğunu
belirtip geç.

`brand`, `slides`, `banner-design`, `design`, `doc-coauthoring`, `mock-asset-provider`, `onboarding-tour` üçlüye **dahil
değildir**; bunlar UI kodu üretmez, çıktı/strateji/varlık üretir. Onlar kendi
kapsam sınırı bölümünde tanımlıdır.

---

## Proje Bazlı Ek Kurallar

> ⛔ **Kural Ekleme ve Mükerrerlik İlkesi:**
> 1. Yukarıdaki global kurallar projeler arası standarttır ve değiştirilmez.
> 2. Projeye özgü bir tasarım/UI kuralı gerekirse, önce yukarıdaki global kurallarla mükerrerlik denetimi yapılır.
> 3. Yeni kural yalnızca bu başlığın altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_