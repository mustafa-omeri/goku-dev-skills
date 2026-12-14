# Cerrahi Referans — Teslim Raporu & Kural-ID'li Bulgu

> Kaynak: `malwarebo/pragmatic-programmer` (scout id 45). 61 kural kopyalanmaz; format deseni alınır.

## 1. Sabit Teslim Raporu (Her Kod Değiştiren Görev Sonunda)

- **Result:** Ne teslim edildi.
- **Changes:** Değişen dosyalar.
- **Verified:** Doğrulananlar (komut + kanıt).
- **Not verified:** Doğrulanmayanlar ve nedeni.
- **Follow-ups:** Kalan işler.

## 2. Kural-ID'li Tek-Satır Bulgu

Her bulgu tek satırda izlenebilir yazılır:

```text
[önem] dosya:satır KURAL-ID: <sorun>. Fix: <düzeltme>.
```

Örnek:

```text
[high] orders:48 DEF-2: bare except tüm hataları yutar. Fix: RequestException yakala ve bağlamla yeniden fırlat.
```

## Bizim Uygulamamız

- `code-review` raporunun sonuna **teslim raporu** bloğu eklenir.
- Bulgular kural-ID ile izlenebilir kılınır.
- Kural setinin kendisi ve hook altyapısı kopyalanmaz.
