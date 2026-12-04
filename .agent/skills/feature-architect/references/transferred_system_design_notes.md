# Cerrahi Entegrasyon Referansı: liquidslr/system-design-notes (Dağıtık Mimari Karar Matrisi)

> **Kaynak Repo:** `https://github.com/liquidslr/system-design-notes`  
> **Hedef Yetenek:** `.agent/skills/feature-architect/` (`02-snr-software-architect` & Konsey mimari değerlendirmeleri)  
> **Kapsam:** Reponun 392 statik PNG görseli ve mülakat anlatımı dışarıda bırakılmıştır; yalnızca dağıtık sistem tasarımında kullanılan **sayısal kapasite tahmini, tutarlılık/quorum, dağıtık işlem (2PC/TC-C/Saga/Event Sourcing), hız sınırlama, fanout ve finansal uzlaştırma** karar matrisleri ayıklanmıştır.

---

## 1. Kaba Kapasite & Gecikme Tahmini (Back-of-the-Envelope Gate)

Yeni bir dağıtık servis veya yüksek trafikli özellik tasarlanırken teknoloji seçmeden önce şu 4 sayısal sınır çıkarılır:
- **Ortalama & Tepe QPS:** `Ortalama QPS = (DAU × günlük_işlem) / 86.400` · `Peak QPS = 2× .. 5× Ortalama QPS`.
- **Depolama & Bant Genişliği:** Kayıt boyutu × günlük işlem × saklama süresi (yıl); ağ üzerinden iletim öncesi sıkıştırma değerlendirilir.
- **Referans Gecikme (Latency) & Erişilebilirlik (SLA) Sınırları:**
  - `L1 Cache`: `0.5 ns` · `RAM`: `100 ns` · `SSD Rastgele Okuma`: `150 µs` · `HDD Seek`: `10 ms` · `DC İçi RTT`: `500 µs` · `Bölgeler Arası DC`: `150 ms`.
  - `99%`: ~3.65 gün/yıl · `99.9%`: ~8.8 saat/yıl · `99.99%`: ~52 dk/yıl · `99.999%`: ~5.3 dk/yıl kesinti.

---

## 2. İletişim Modeli, Dağıtık İşlemler & Teslimat Garantisi

### 2.1 Senkron vs. Asenkron
- **Senkron (HTTP/gRPC):** Basit ve düşük ölçekte uygundur; ancak zincir uzadıkça gecikme artar, alt servis arızası kullanıcıya yansır (zayıf hata izolasyonu) ve ani trafik artışını tamponlayamaz.
- **Asenkron Kuyruk:** Üretici/tüketiciyi ayrıştırır ve bağımsız ölçekler. Tek alıcılı (*point-to-point*) veya çoklu alıcılı (*pub/sub* — bir olayın birden fazla yan etkiyi tetiklediği durumlar) seçilir.

### 2.2 Dağıtık Transaction Seçim Matrisi
| Mekanizma | Çalışma Şekli | Avantaj | Risk / Kısıt | Ne Zaman Seçilir? |
|---|---|---|---|---|
| **2PC (Two-Phase Commit)** | Prepare + Commit/Abort kilitli faz | Atomik tek işlem görünümü | Kilit çekişmesi, yüksek gecikme, koordinatör SPOF | Düşük/orta hacimli güçlü ACID zorunluluğu |
| **TC/C (Try-Confirm/Cancel)** | Kaynak rezervi (`Try`) → `Confirm` veya telafi (`Cancel`) | Paralel çalışabilir (düşük gecikme), DB bağımsız | Uygulama katmanı karmaşıklığı; *phase status table* ve `out-of-order` bayrağı şart | Düşük gecikme isteyen paralel dağıtık işlemler |
| **Saga** | Sıralı yerel işlemler + hata anında tersine telafi | Mikroservis uyumlu; **Orchestration** akışı merkezileştirir (**Choreography** mantığı dağıtır) | Lineer (seri) yürütme; ara tutarsız durum görülebilir | Çok adımlı mikroservis iş akışları (Orchestration tercih edilir) |
| **Event Sourcing** | Değişmez komut/olay kuyruğu + deterministik state machine | Tam denetim izi ve baştan oynatma (*replayability*) | Dış G/Ç ve rastgelelik state machine dışına alınmalıdır | Finansal cüzdan, denetim zorunluluğu ve hata sonrası durum yeniden kurulumu |

> **TC/C Kritik Kuralı:** Ara tutarsız durumda kullanıcının harcama yapamaması için kesinti/rezervasyon (`-$X`) adımı her zaman ekleme (`+$X`) adımından **önce** yürütülür.

### 2.3 Exactly-Once İşleme & Hata Kuyrukları
- `Exactly-Once = At-Least-Once (Retry) + At-Most-Once (Idempotency)`.
- **Retry Stratejisi:** Varsayılan olarak **Exponential Backoff** + sunucu `Retry-After` başlığı kullanılır. Kalıcı hatalar **Dead-Letter Queue (DLQ)** içine alınır.
- **Idempotency:** İstemciden UUID `Idempotency-Key` alınır ve veritabanında `UNIQUE` kısıtı ile yinelenen kayıt engellenir; harici servislere (örn. PSP) aynı anahtar/nonce iletilir.

---

## 3. Veri Dağıtımı, Tutarlılık & Arıza Toleransı

- **Sharding / Partitioning:** Sunucu sayısı değiştiğinde tüm anahtarların yer değiştirmemesi için `hash(key) % N` yerine **Consistent Hashing + Virtual Nodes** (sunucu kapasitesiyle orantılı sanal düğüm) kullanılır; hotspot ve dengesiz dağılımı azaltır.
- **CAP & Quorum (`N / W / R`):** Gerçek dağıtık sistemlerde ağ bölünmesi (`P`) kaçınılmaz olduğundan **CP** (tutarlılık öncelikli, ör. finans) veya **AP** (erişilebilirlik öncelikli) seçilir.
  - `W + R > N` → **Güçlü tutarlılık** (standart başlangıç: `N=3, W=2, R=2`).
  - `R=1, W=N` → Hızlı okuma · `W=1, R=N` → Hızlı yazma.
- **Çakışma & Arıza Mekanizmaları:**
  - **Arıza Tespiti:** Tek düğümün beyanı yetmez; **Gossip Protocol** ile en az 2 bağımsız kaynak üzerinden düğüm çevrimdışı işaretlenir.
  - **Geçici Arıza:** **Sloppy Quorum + Hinted Handoff** (geçici sağlıklı düğümlere yaz, dönünce geri aktar).
  - **Kalıcı Senkronizasyon & Çakışma:** Replikalar arası fark tespiti için **Merkle Tree**, eşzamanlı yazma çakışması tespiti için **Vector Clock** kullanılır.

---

## 4. Hız Sınırlama (Rate Limiter) & Fanout Desenleri

| Alan | Seçenekler | Mimari Trade-Off |
|---|---|---|
| **Rate Limiter Algoritması** | `Token Bucket` · `Leaking Bucket` · `Fixed Window` · `Sliding Window` | **Token Bucket:** Ani trafik sıçramalarını (burst) destekler, bellek dostudur. **Leaking Bucket:** Sabit çıkış hızı sağlar, burst'ü geciktirir. **Fixed Window:** Pencere sınırlarında kota taşmasına yol açabilir. **Sliding Window:** Sınır hatasını önler. Dağıtık ortamda API Gateway + merkezi atomik sayaç (Redis) + `Retry-After` ile uygulanır. |
| **Fanout (Akış Yayılımı)** | `Fanout-on-Write (Push)` · `Fanout-on-Read (Pull)` · `Hibrit` | **Push:** Okuma çok hızlıdır ama yüksek bağlantılı/celebrity hesaplarda yazma fırtınası yaratır. **Pull:** Pasif kullanıcıda ucuzdur, okumada gecikme artar. **Hibrit:** Normal hesaplar için kuyruk üzerinden Push, yüksek bağlantılı hesaplar için okuma anında Pull kullanılır. |

---

## 5. Finansal & Kritik Durum Sistemleri Kuralları

1. **Hassas Tutar Tipi:** Para/miktar alanları kayan noktalı (`double`/`float`) **tutulmaz**; hassasiyet kaybını önlemek için `string` veya tam ölçekli decimal (`NUMERIC`/`BigDecimal`) kullanılır.
2. **Double-Entry Ledger:** Her finansal hareket en az iki hesaba borç (*debit*) ve alacak (*credit*) olarak yazılır; tüm kayıtların net toplamı daima `0` olur.
3. **Gecikmeli Dış İşlem & Uzlaştırma (Reconciliation):** Harici ödeme/entegrasyon adımları (3DS, manuel risk incelemesi) senkron beklenmez; `NOT_STARTED -> EXECUTING -> SUCCESS/FAILED` durum makinesi, webhook + polling yedeği ve periyodik **Reconciliation** (dış mutabakat dosyası vs. iç ledger/wallet karşılaştırması) ile kapatılır.
