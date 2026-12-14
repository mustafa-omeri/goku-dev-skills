# Cerrahi Referans — Otonom Döngü (Ralph Loop)

> Kaynak: `snarktank/ralph` (scout id 39). Kavram alınır; shell/Amp/Claude bağımlılığı alınmaz.

## Doktrin

- **Bellek = dosya + git geçmişi**; model bağlamı değil.
- Her tur: **yeni ve temiz bağlamlı** bir ajan örneği başlatılır (bağlam çürümesine karşı).
- Tur başına **tek hikâye**; hikâye bir bağlam penceresine sığacak kadar küçük olmalı.
- Git commit = ilerleme kaydı; `progress` dosyası = öğrenim günlüğü; `prd.json` = iş listesi.
- Ajan, tur sonunda ilgili `AGENTS.md`/kuralları öğrendikleriyle günceller.
- **Durma koşulu:** tüm hikâyeler `passes:true` → tamamlanma sözü yazılır ve döngü kapanır.

## Bizim Uygulamamız (Sıfır Dış Runtime)

- `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` her turun kapısıdır;
  yeşil değilse tur kapanmaz.
- Makul tur tavanı (ör. 10) ve **hikâye başına tek commit** kuralı uygulanır.
- Her tur sonunda `HANDOFF.md` §3 güncellenir; test edilmiş hikâye `passes:true` işaretlenir.
- Kalıcı bağlam kaybı yasak: ilerleme yalnız git ve durum dosyasından okunur.
