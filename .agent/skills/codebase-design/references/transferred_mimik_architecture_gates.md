# Mimari Sınır Kapıları & Anti-Drift Desenleri (Mimik Referansı)

> Kaynak: `westpoint-io/mimik` (MIT — `scripts/check-capture-states.mjs`, `check-exports.mjs`, `apps/desktop/scripts/foreign-binaries.cjs`, `biome.json`, `AGENTS.md`, `guides/snapshot-hash.ts`).
> Opsiyonel mühendislik deseni — `skillSetWorks`'e yeni Node/Biome bağımlılığı veya zorunlu gate eklemez.

## 1. Tek-Satırlık / Mikro Statik Mimari Kapılar

Düz yazı kuralı yerine 20–100 satırlık sıfır-bağımlılıklı betiklerle korunabilecek yüksek kaldıraçlı desenler:

1. **Tek State Kaynağı (`state-literal ban`):** Durum makinesi durumlarını (`'IDLE'`, `'ARMED'`, `'RECORDING'`, `'PAUSED'` gibi) kanonik dosya dışında metin sabiti olarak yazmayı yasaklar. Yeni proje 2+ dosyada state string drift yaşadığında eklenir.
2. **Restricted Import Sınırları:** Ortak paketlerin (`packages/*`) uygulama katmanından (`apps/*`) import yapmasını lint/static kontrolle engeller; bağımlılık yönü daima tek taraflıdır.
3. **1-Export-Per-File & No-Barrel Disiplini:** Büyük monorepolarda bileşen dosyasının yardımcı fonksiyon barındırmamasını ve barrel (`index.ts`) re-export kirliliğini AST ile sınırlar (`packages/ui/src/index.ts` gibi tek açık kapı hariç).
4. **Magic-Byte İkili Mimari Doğrulaması (`foreign-binaries`):** Çoklu-platform paketlemede klasör adına **güvenilmez** (upstream dizinleri yanlış mimari barındırabilir). Dosya başlığı okunarak gerçek format doğrulanır: Mach-O (`0xfeedfacf`/`0xcafebabe`), ELF (`0x7f454c46`), PE (`0x4d5a`).

## 2. `Intentional Differences` Anti-Drift Sözleşmesi

Çok-yüzeyli (web + mobil + masaüstü) veya kardeş repolu projelerde `AGENTS.md` / `PROJECT_BRIEF.md` içine kısa bir **Kasıtlı Farklar** tablosu eklenir:

| Konu | Yüzey A | Yüzey B | Neden Kasıtlı (Drift Değil) |
|---|---|---|---|
| Örn. Ekran görüntüsü saklama | `Blob` (IndexedDB) | PNG dosya + `src` URI | Tarayıcı vs masaüstü süreç sınırı |
| Örn. Başlangıç durumu | Doğrudan `RECORDING` | `ARMED` -> Start | Alan seçimi ön adımı |

> Bu tablo, AI ajanlarının platform-özel kasıtlı farkları "hata/drift" sanıp yanlışlıkla eşitlemeye çalışmasını engeller.

## 3. Deterministik Snapshot Hash & Maliyetli Import İzolasyonu

- **Deterministik Diff (`stableStringify` + `hashPayload`):** Nesne anahtarlarını sıralayıp `undefined` alanları atlayarak JSON üret; hash ve snapshot farkları anahtar sırası gürültüsünden etkilenmez.
- **Lazy Yetenek Sondası (`video-support` deseni):** Destek kontrolü (`canExportVideo` vb.) yapan modül, ağır encode/render kütüphanelerini (`mediabunny`, `pdf`, `ffmpeg`) asla eager import etmez.
- **Unicode Codepoint Karakter Limiti (i18n Seam):** Mağaza/SEO metadata sınırları (`store_title`, `meta_description`) UTF-16 `.length` yerine codepoint (`[...value].length` / Python `len(str)`) ile ölçülür; hedef projede mağaza yerelleştirmesi eklendiğinde `i18n_checker.py` içine opsiyonel bayrak olarak açılabilir.
- **Hafif Bağlam Promptu (~50–100 token):** Mümkün olduğunda ekran görüntüsü yerine yapısal DOM/erişilebilirlik özeti gönderilir; vision çağrılarına göre 15–30× daha ucuz ve hızlıdır.
