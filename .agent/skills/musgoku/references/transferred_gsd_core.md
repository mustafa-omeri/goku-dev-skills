# Cerrahi Referans — GSD Core: Bağlam Çürümesi, Faz Döngüsü ve Temiz Bağlamlı Executor

> Kaynak: `open-gsd/gsd-core` (scout id 38). Cerrahi alıntı; 4607 dosyalık depo kopyalanmaz.

## 1. Bağlam Çürümesi (Context Rot) Doktrini

- Bağlam penceresi doldukça yanıt kalitesi düşer; buna **bağlam çürümesi** denir.
- Çözüm: Ağır **araştırma / planlama / uygulama** işlerini ana oturumda değil, her seferinde
  **temiz bağlamlı alt ajanlarda** çalıştır.
- Ana oturum yalnız yönlendirme, onay ve sentez taşır; ham araştırma yükünü taşımaz.

## 2. Faz Döngüsü (Discuss → Plan → Execute → Verify → Ship)

1. **Discuss:** Kod yazılmadan önce kararlar toplanır.
2. **Plan:** Araştır → parçala → planın tek bir bağlam penceresine sığdığını doğrula.
3. **Execute:** Planlar paralel dalgalarda; her executor **temiz bağlamla** başlar.
4. **Verify:** Ne yapıldığı adım adım yürütülür; "bitti" demeden önce teşhis + onarım.
5. **Ship:** PR açılır, faz arşivlenir, sonraki faza geçilir.

## 3. Compact Ajan Varyantı

- Her ağır ajan rolü için iki sürüm tutulur: **tam** ve **sıkıştırılmış**.
- Rolün token bütçesine göre sürüm seçilir (mekanik izleme → sıkıştırılmış sürüm).

## 4. Bizim Uygulamamız

- `musgoku` Adım 3 iş akışına "temiz bağlamlı executor" notu eklenir.
- 5 katmanlı dikey dilim ve `run_all_gates.py --self-check` ile birleştirilir.
- GSD'nin kendi kurulum ağacı ve `agents/` klasörü **kopyalanmaz** (zero-bloat).
