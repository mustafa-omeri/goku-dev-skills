# Cerrahi Referans — Otonom Döngü CLI & Şablon Kalıtımı

> Kaynak: `iannuttall/ralph` (scout id 40). Snarktank döngüsünün minimal CLI eşleniği.

## Şablon Kalıtımı (Tek Kural)

- Proje-içi şablonlar (`.agents/ralph/`) varsa gömülü varsayılanları **ezer**; yoksa gömülü
  varsayılan kullanılır.
- Durum ve loglar her zaman proje kökündeki **tek bir durum klasöründe** tutulur.

## Bizim Uygulamamız

- Otonom döngüde (bkz. `transferred_ralph_loop.md`) "proje-içi şablon override + tek durum
  klasörü" kuralı geçerlidir.
- CLI ve `dev-browser` / `commit` skill'leri kopyalanmaz; mevcut `commit` ve `smoke-test`
  yeteneklerimiz yeterlidir.
