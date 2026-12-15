# Denetçi Kaydı

son_denetim: 2026-12-15
bilgi_sürümü: 2026-12-15
kademe: T0+T2

## Açık Bulgular
- [P3/DÜŞÜK] `.agent/skills/musgoku/scripts/check_feature_map.py` — `detect_drift()` şu an modül çağrısıyla çalışıyor; sonraki sprintte CLI `--scan-drift` bayrağıyla `fa_scan` bağlanabilir.
- [P5/DÜŞÜK] `docs/temps/makale-SpaceX-Loren.md` — geçici kaynak dosyası; çalışma tamamlandıktan sonra arşivlenebilir veya temizlenebilir (modelin eski taslak kopyalamasını önlemek için).

## Kararlar
- 2026-12-15 [P1, P4, P6] `GSW-FEAT-032` Council K1–K5: 9 ince wrapper konsolide (`53→45`), `check_excuse_comments.py` mekanik kilidi, 3-kademeli hibrit denetçi (`T0→T1→T2`), tip-uyarlamalı `FEATURE_MAP`, Hermes `SOUL.md` (`raw/literatur/` sınırı, kardeş takip `SB-FEAT-040`).

## Kapananlar
- 2026-12-15 [P1] `check_excuse_comments.py` varsayılan akışı hem unstaged hem `--cached` staged diff tarayacak şekilde sertleştirildi (bağımsız alt ajan bulgusu #1).
- 2026-12-15 [P4] `external_audit.py` başarılı yanıt maskelemesine özel anahtar tam-eşleşme `.replace(api_key, "[REDACTED]")` eklendi (bağımsız alt ajan bulgusu #4).
- 2026-12-15 [P6] Her-tur sabit bağlam `40562B → 29998B (−26.0%)`, `rules/` `245592B → 140656B (−42.7%)`, vurgu `265 → 81 (−69.4%)`, 119 vakalı routing regresyonu PASS.
- 2026-12-15 [Alıntı Doğrulaması] Bağımsız alt ajanın alıntıladığı `.agent/templates/HERMES_LITERATURE_SOUL.template.md:11` ve `.agent/AGENTS.md:81` satırları dosyada doğrulandı.
