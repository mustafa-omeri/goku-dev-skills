# Cerrahi Referans — Büyük Araç Çıktısı Politikası (Context Mode)

> Kaynak: `Domush/antigravity-plugin-context-mode` (scout id 48). Node eklentisi alınmaz; politika alınır.

## Sorun

Büyük araç çıktıları (build log, git diff, dev log) doğrudan bağlama dökülünce **ajan amnezisi**,
hız kaybı ve kota tüketimi oluşur.

## Politika (Eşik Tabanlı)

- Eşik (ör. 8 KB) üzeri ham çıktı bağlama **alınmaz**; önce yakala-özetle-kısalt uygulanır.
- **Muaf tipler:** görüntü, doküman, ek ve küçük çıktılar.
- Bağlama yalnız özet ve ilgili satırlar (hata/uyarı/kritik satır) girer.
- Özet üretilirken `grep` ve satır filtresiyle yukarı akışta daraltılır.

## Bizim Uygulamamız

- `references/context-compression-headroom.md` doktriniyle birleştirilir; bu politika eşik
  kuralını somutlar.
- Eklenti kodu ve hook altyapısı kopyalanmaz.
