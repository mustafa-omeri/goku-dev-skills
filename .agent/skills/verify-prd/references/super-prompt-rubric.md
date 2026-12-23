# `/verify-prd` Faz 6: Zenginleştirilmiş Süper Prompt Rubriği

> Bu rubrik, `/verify-prd` akışının **en sonunda** her seferinde çalıştırılan 5 boyutlu derinlemesine inceleme protokolüdür.
> Ortak doğrulama sözleşmesi: [`independent-verifier.md`](../../../references/independent-verifier.md) (`T0 → T1 → T2`, `[KANITSIZ]` reddi).

## 1. Zenginleştirilmiş Süper Prompt Metni

Temel kullanıcı sorusu:
> *"Projeyi dikkatlice inceleyip teknoloji, optimizasyon, mimari açıdan, kullanım pratiği ve gerçek sonuç dönmesi açısından detaylıca inceler misin?"*

Ajan, Faz 0–5 denetimleri ve `verify_prd_auditor.py --root . --super-prompt` çıktısı tamamlandıktan sonra bu soruyu aşağıdaki **5 eksenli kanıt protokolüyle** yanıtlar:

1. Her eksende önce T0 deterministik sinyallerini (`dimensions`, `metrics`, `stack_profile`, build/test komutları) baz al.
2. Kod tabanından doğrudan okuduğun `dosya:satır` veya çalıştırılan komut çıktısı ile kanıt göster; kanıtı olmayan yargıyı **`[KANITSIZ]`** işaretle ve varsayım üretme.
3. Yargı gerektiren mimari/performans kararlarında `independent-verifier.md` T1/T2 izolasyonunu uygula; alıntıladığın en az 2 satırı dosyada doğrula.

---

## 2. 5 Eksenli İnceleme Rubriği

| # | Eksen | T0 Deterministik Girdiler | Kod & Runtime İnceleme Kontrol Listesi | Durum Ölçeği |
|---|---|---|---|---|
| 1 | **Teknoloji & Stack Sağlığı** | `dimensions.technology`, `stack_profile`, `SCHEMA_SOURCE_CONFLICT`, `--run-build` | Framework/dil sürümleri tutarlı mı? Çakışan şema kaynağı, ölü bağımlılık, tip baypası (`as any`, `@ts-ignore`) veya kırık build/config var mı? Yeni kütüphane API varsayımları `context7` ile doğrulandı mı? | `Sağlam` · `Riskli` · `Kırık` |
| 2 | **Optimizasyon & Performans** | `dimensions.optimization`, `STATIC_N_PLUS_ONE_CANDIDATE`, `BUNDLE_BUDGET_RISK`, `EAGER_SUBROUTER_BUNDLE`, `check_bundle_limits.py` | Döngü içi DB/ORM çağrısı (N+1), gereksiz re-render, ağ waterfall'ı, code-splitting/lazy-load eksiği, `@CacheEvict` / `invalidateQueries` kopukluğu, eksik DB indeksi veya ağır bundle var mı? | `Sağlam` · `Riskli` · `Kırık` |
| 3 | **Mimari & Kod Sağlığı** | `dimensions.architecture`, `CIRCULAR_MODULE_DEPENDENCY`, `LAYER_DRIFT`, `DTO_CONTRACT_MISMATCH`, `BACKEND_AUTHORIZATION_GAP` | Modül sınırları ve 5 katmanlı dikey dilim (DB → Backend/RPC → İstemci → UI → Döngü Kapanışı) korunuyor mu? Döngüsel bağımlılık (SCC), katman sızıntısı, mutasyonlarda `Idempotency-Key`/`@Version` ve yetkilendirme/sahiplik boşluğu var mı? | `Sağlam` · `Riskli` · `Kırık` |
| 4 | **Kullanım Pratiği & Operasyon** | `dimensions.usability`, `STUB_PAGE`, `BROKEN_ROUTE`, `UNMOUNTED_COMPONENT`, `UNWIRED_ACTION_PROP`, `metrics.has_user_test_guide` | Gerçek kullanıcı akışı (giriş → işlem → geri bildirim → döngü kapanışı) pürüzsüz mü? Empty/error/loading (skeleton) durumları, 375px mobil uyum, `KULLANICI_TEST_REHBERI.md` ve gözlemlenebilirlik (`health`/structured logging/tracing) yerinde mi? | `Sağlam` · `Riskli` · `Kırık` |
| 5 | **Gerçek Sonuç Dönmesi (Anti-Phantom)** | `dimensions.real_outcomes`, `LOCALSTORAGE_PHANTOM_PERSISTENCE`, `UI_WITHOUT_BACKEND`, `STALE_VIEW_REFERENCE`, `VIEW_COLUMN_MISMATCH`, `UNCOVERED_PRD_REQUIREMENT`, `metrics.traceability_coverage_pct` | Üretim kodunda mock/hardcoded dizi, sahte yeşil test, sadece `localStorage`'a yazan sahte kalıcılık veya sessiz `undefined` dönen view/RPC kolonu var mı? Web-first E2E / canlı smoke (`smoke-test` / Playwright / `chrome-devtools-mcp`) gerçek veriyle uçtan uca sonuç döndüğünü kanıtlıyor mu? | `Sağlam` · `Riskli` · `Kırık` |

---

## 3. Standart Bölüm 7 Çıktı Şablonu

```markdown
#### 7. Süper Prompt: 5 Boyutlu Derinlemesine Değerlendirme
> Prompt: *"Projeyi dikkatlice inceleyip teknoloji, optimizasyon, mimari, kullanım pratiği ve gerçek sonuç dönmesi açısından dosya:satır kanıtlarıyla detaylıca incele."*

| Eksen | Durum | T0 Sinyal | Birincil Kanıt (`dosya:satır` / komut) | Öncelikli Cerrahi Aksiyon |
|---|---|---|---|---|
| 1. Teknoloji & Stack | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt veya `[KANITSIZ]`] | [Somut öneri] |
| 2. Optimizasyon & Performans | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt veya `[KANITSIZ]`] | [Somut öneri] |
| 3. Mimari & Kod Sağlığı | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt veya `[KANITSIZ]`] | [Somut öneri] |
| 4. Kullanım Pratiği & Operasyon | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt veya `[KANITSIZ]`] | [Somut öneri] |
| 5. Gerçek Sonuç Dönmesi | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt veya `[KANITSIZ]`] | [Somut öneri] |

- **Genel Gerçeklik Hükmü:** [Üretime Hazır / Koşullu Hazır / YARIM — tek cümle kanıt özeti]
- **En Yüksek Kaldıraçlı 3 İyileştirme (özet; tüm eksen bulguları kırpılmadan `docs/assurance/ledger.json` defterindedir):**
  1. [Eksen] `dosya:satır` → [Değişiklik] · [Beklenen etki]
  2. [Eksen] `dosya:satır` → [Değişiklik] · [Beklenen etki]
  3. [Eksen] `dosya:satır` → [Değişiklik] · [Beklenen etki]
```
