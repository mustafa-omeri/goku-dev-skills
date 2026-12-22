# Tremor Mikro-Veri Görselleştirme Spesifikasyonu (`transferred_tremor_microviz.md`)

> Kaynak: [`tremorlabs/tremor`](https://github.com/tremorlabs/tremor) (Apache 2.0, son commit `2025-10-10` — React 18.3 / Recharts 2.15).
> **Politika:** Depo 14+ aydır pasif olduğundan ham TSX kopyalanmaz ve paket kurulmaz. Yalnız standart `shadcn/ui`'da bulunmayan **4 kompakt operasyonel mikro-görselleştirme deseni** ve Recharts yardımcıları **semantic token + WCAG düzeltmesiyle** burada referans olarak tutulur.

## 1. Zorunlu Uyarlama Kuralları (Tremor'dan Farklarımız)
| Tremor Varsayılanı | Bizim Standart (`shadcn.csv` + `DESIGN.md`) |
|---|---|
| `bg-blue-500`, `text-gray-900`, `bg-blue-200 dark:bg-blue-900` | Semantic CSS değişkenleri (`bg-primary`, `text-foreground`, `bg-muted`) / `chartConfig` |
| `tremor-id="tremor-raw"` & `tailwind-variants` | Standart `cva` + `cn()` |
| `@remixicon/react` | `lucide-react` (veya proje ikon seti) |
| `Tracker` içinde `<div onClick>` trigger | **Gerçek `<button type="button">` + `focus-visible:ring-2` + `aria-label`** |
| Doğrudan `<ResponsiveContainer>` | `<ChartContainer config={chartConfig}>` + sabit yükseklik kapsayıcı (`h-72`, `h-12`) |

## 2. Dört Mikro-Görselleştirme Anatomisi

### A. `Tracker` (Uptime / Günlük Durum Şeridi)
- Sabit yükseklikli yatay flex şerit (`flex h-8 w-full items-center gap-[1px]`).
- Her blok bir durum dilimidir (`operational` / `degraded` / `downtime` / `inactive`); mobil kırılımda (`<640px`) son 30, tablette son 60, masaüstünde son 90 dilim gösterilir.
- **A11y:** Her blok klavyeyle odaklanabilir `<button>` olmalı, `aria-label="${date}: ${status}"` taşımalı; renk tek gösterge olmamalı (tooltip/ozet metniyle destekle).

### B. `BarList` (Sıralanabilir Yatay Metrik Listesi)
- En fazla 10–15 kategori için tablo yerine hızlı karşılaştırma listesi (`aria-sort`).
- Genişlik hesabı: `value === 0 ? 0 : Math.max((value / maxValue) * 100, 2)` (küçük sıfır-dışı değerleri görünür tutar).
- Sayısal sağ sütun zorunlu `tabular-nums`; tıklanabilir satırlar `<button>` olarak render edilir; içteki `<a href>` tıklaması `e.stopPropagation()` ile izole edilir.

### C. `CategoryBar` (Eşik İşaretçili Segmentli Dağılım Çubuğu)
- Toplam bütçe / kota / hedef dağılımını tek ince şeritte (`h-2 rounded-full gap-0.5 overflow-hidden`) gösterir.
- `marker` değeri `[0, sum(values)]` aralığına clamp edilir; işaretçide `ring-2 ring-background` kontrast halkası kullanılır.
- Etiket çakışmasını önlemek için ardışık segment yüzdeleri `<%10` olduğunda ara etiketler gizlenir; min (`0`) ve max etiketleri her zaman görünür, tüm sayılar `tabular-nums`.

### D. `SparkChart` (`SparkAreaChart` / `SparkBarChart` / `SparkLineChart`)
- KPI kartı içi mikro-trend (`h-12 w-28`), eksen/legend/grid kapalı; `gradient` / `solid` / `none` dolgu modu.
- `useId()` ile benzersiz SVG `<linearGradient id>` üret (aynı sayfada çoklu kartta ID çakışmasını önler).
- Tekil anlam için kartta mutlaka sayısal başlık + delta (`tabular-nums`) ve kısa trend özeti bulunur.

## 3. Recharts Yardımcı Desenleri & Bilinen Tuzak
- **`getYAxisDomain(autoMinValue, minValue, maxValue)`:** `[autoMinValue ? "auto" : (minValue ?? 0), maxValue ?? "auto"]`.
- **Responsive Legend Slider:** `ResizeObserver` / `useOnWindowResize` ile dar ekranda taşan legend öğelerine sol/sağ kaydırma butonu ekle (`W3` gereği filtre sekmeleri için kaydırma yerine `flex-wrap`/drawer kullan).
- **Bilinen Tremor Kontrat Tuzağı (`hasOnlyOneValueForKey`):** `tremor/src/utils/hasOnlyOneValueForKey.ts` fonksiyonu tüm nesnelerde **aynı değer** varken `false` döner (aslında "özellik en fazla 1 nesnede tanımlı mı" kontrolü yapar). Kullanılacaksa adı `hasAtMostOneKeyOccurrence` olarak düzeltilmeli.
