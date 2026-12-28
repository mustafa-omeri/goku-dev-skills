# Privacy, Export Redaction & Error-Echo Invariants (Mimik Referansı)

> Kaynak: `westpoint-io/mimik` (MIT — `transfer/scrub.ts`, `transfer/bundle.ts`, `blur/patterns.ts`, `capture/ai/errors.ts`).
> Opsiyonel mühendislik deseni — zorunlu bağımlılık veya paket eklemez.

## 1. Paylaşım / Export Temizleme Değişmezleri (Privacy-by-Construction)

1. **URL Token & Query Kırpma (`trimUrl`):** Dışa aktarılan bağlantılar varsayılan olarak yalnız `origin + pathname` (veya `origin`) taşır; oturum token'ı taşıyabilen `?query` ve `#hash` parametreleri açık tercih olmadan dışarı çıkmaz.
2. **Percent-Encoded URL & Çoklu Tırnak Temizleme (`scrubUrl` / `scrubValues`):**
   - Path segmenti, query değeri ve `#hash` parçası `decodeURIComponent` ile açılıp kontrol edilir; `+` boşluk olarak ele alınır; eşleşme varsa yeniden `encodeURIComponent` ile maskelenmiş biçimde yazılır.
   - `""`, `«»`, `“”`, `「」`, `『』` gibi tırnak içi kullanıcı girdileri ile ≥4 karakterlik ham değerler metin içinde `…` ile değiştirilir.
3. **Kalıcı Piksel / Redaksiyon Gömme:** Maskeleme katmanı yalnız UI/overlay olarak bırakılmaz; dışa aktarım ve paylaşım öncesi render aşamasında veriye/piksele kalıcı olarak gömülür (geri açılamaz).
4. **Sınırda Şifre Düşürme:** Parola alanı değerleri native/FFI/istemci sınırında düşürülür; üst katmanlara yalnız uzunluk veya maskeli durum geçer.
5. **Ham Transkript / İç Durum İzolasyonu:** Ses transkripti, geçici hata bayrağı (`aiPending`) ve dahili kimlikler dışa aktarım paketine girmez; silme işlemi ilgili alt kayıtlardan izi temizleyip içerik hash'ini yeniden hesaplar.

## 2. API Hata Mesajlarında Anahtar Yankısı Yasağı (Rejected Key Echo)

- Bazı LLM/harici API sağlayıcıları `401`/`403` yanıt gövdesinde gönderilen API anahtarını geri yansıtır.
- **Kural:** Reddedilen anahtarın ham yanıt gövdesi **asla** hata mesajına, kullanıcı bildirimine veya loga eklenmez.
- Hatalar `lastError`/`cause` zincirinde sınırlı derinlikle (ör. ≤5) taranıp aksiyon-odaklı sınıflara ayrılır: `rejected` (401/403), `no-credits` (402), `rate-limited` (429), `model-invalid` (404), `quota` (413), `network` (diğer HTTP), `unknown`.

## 3. Yapısal Sınırlama Dürüstlük Tablosu (False GDPR/KVKK Confidence Kalkanı)

PII maskeleme / otomatik gizleme sağlayan her özellik, dokümantasyonunda **neleri kapsamadığını** açık bir tabloda beyan eder:

| Kapsam Dışı Yüzey | Neden |
|---|---|
| `iframe` (cross-origin) | Ana sayfa betiği erişemez |
| Shadow DOM | Üst doküman taraması shadow root içine inmez |
| `<canvas>` / görsel içi metin | DOM metni değil pikseldir |
| CSS `::before` / `::after` | Metin düğümü (text node) değildir |
| `<select>` / `<option>` & salt attribute (`title`, `alt`) | Yalnız görünür text node ve input değerleri taranır |
| Maskeleme kapandıktan sonra gelen SPA re-render | Tarama bittiği için yeni içerik yeniden maskelenmelidir |

## 4. Hızlı Denetim Kontrol Listesi

- [ ] Export/share paketlerinde query string ve ham kullanıcı girdileri temizleniyor mu?
- [ ] `401`/`403` hata mesajları sağlayıcı yanıt gövdesini (anahtar yankısı riski) gizliyor mu?
- [ ] Parola değerleri sınırda düşürülüyor mu?
- [ ] Otomatik PII/blur araçları yapısal sınırlamalarını kullanıcıya açıkça beyan ediyor mu?
