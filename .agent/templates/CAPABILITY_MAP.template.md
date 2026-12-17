# CAPABILITY_MAP.md — Canlı Ürün Yetenek Ağacı

> Bu dosya projenin yaşayan yetenek haritasıdır. Detaylı Gherkin senaryoları `specs/capabilities/<domain>/<feature>.feature`, makine grafı `docs/app-map.graph.json`, akış şemaları `docs/diagrams/<flow_id>.mmd` dosyalarındadır.
> `docs/FEATURES.md` `/verify-prd` denetim defteri olarak korunur; bu dosya ise ürünün uçtan uca yetenek indeksidir.

- **Schema Version:** `1.0.0`
- **Son Kod-Spec Senkronu:** `<YYYY-MM-DDTHH:MM:SSZ>`
- **Son Testunex Koşumu:** `<run_id | PENDING>`
- **Minimum Kapsama Eşiği:** `%90` (Route, Modal, Endpoint, Graf Kenar/Dal)

## Kapsama Özeti

| Metrik | Kapsanan | Keşfedilen (Kod) | Oran | Durum |
| :--- | :---: | :---: | :---: | :--- |
| Domain | 0 | 0 | 0% | PENDING |
| Route / Ekran | 0 | 0 | 0% | PENDING |
| Modal / Dialog | 0 | 0 | 0% | PENDING |
| API Endpoint | 0 | 0 | 0% | PENDING |
| Graf Kenar / Dal (Edge) | 0 | 0 | 0% | PENDING |
| Untracked Yüzey | - | 0 | - | OK |

## Yetenek Ağacı

### Domain: `<domain>` (<Domain Başlığı>)

| Flow ID | Yetenek | Risk | Roller | Route / Modal | API Endpoint | Kanonik Spec | Sequence Diyagram | Son Durum |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| `<DOM>-01` | `<Özellik Adı>` | P0 | `user` | `/route`, `<ModalName>` | `GET /api/...`, `POST /api/...` | `specs/capabilities/<domain>/<feature>.feature` | `docs/diagrams/<DOM>-01.mmd` | `PENDING` |

## Kapsanmayan Yüzeyler (Untracked Surface / Drift Kuyruğu)

> `test_spec_scanner.py` veya Testunex tarafından kodda/çalışma zamanında bulunup yukarıdaki ağaçta eşleşmeyen yüzeyler buraya yazılır. Bu liste boşalmadan Completeness Gate yeşil dönmez.

| Tip | Yüzey / Yol | Tespit Kaynağı | Tespit Tarihi | Aksiyon |
| :--- | :--- | :--- | :--- | :--- |
| - | Yok | - | - | - |
