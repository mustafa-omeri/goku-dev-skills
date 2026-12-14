# Cerrahi Referans — Toplu Araç Çağrısı & Oturum Snapshot

> Kaynak: `INK-Q/agy-fast` (scout id 50). TypeScript MCP eklentisi alınmaz; desen alınır.

## 1. Toplu Araç Çağrısı (Batching)

- Sık aramaları, çok dilli sembol outline'larını ve çok dosyalı düzenlemeleri **tek araç
  çağrısında** topla.
- Amaç: daha az tur, daha az bağlam yükleme, daha az kota tüketimi.

## 2. Oturumluk Workspace Snapshot

- Oturum başında bir kez hafif bir workspace anlık görüntüsü (dosya ağacı/özet) enjekte et.
- Böylece her turda tam ağaç taramasına gerek kalmaz.

## 3. Atomik Çok-Dosya Düzenleme

- İlişkili dosyaları tek atomik düzenlemede değiştir; kısmi uygulama riskini azalt.

## Bizim Uygulamamız

- `references/token-efficient-communication.md` ve
  `references/context-compression-headroom.md` referanslarına bağlanır.
- TypeScript MCP paketi kopyalanmaz; yalnız batching ve snapshot deseni alınır.
