# Cerrahi Referans — Resmî ralph-loop Durma Koşulu

> Kaynak: `anthropics/claude-plugins-official` (scout id 41). Yalnız durma mekaniği alınır.

## Durma Koşulu Mekaniği

- Döngü, ajanın **erken durmasını engelleyen** bir Stop hook ile korunur.
- **Tamamlanma sözü (completion promise):** Ajan yalnız açık bir tamamlanma işareti
  yazdığında döngü sonlanır.
- Bitmemiş iş varsa hook ajana devam etmesini bildirir.

## Bizim Uygulamamız

- Otonom döngü (bkz. `transferred_ralph_loop.md`) durma koşulu bu mekanikle hizalanır:
  tamamlanma işareti veya `passes:true` sağlanmadan döngü kapanmaz.
- Çarşıdaki 45 eklenti kopyalanmaz; mevcut `code-review`, `frontend-design` ve
  `skill-creator` yeteneklerimiz esastır.
