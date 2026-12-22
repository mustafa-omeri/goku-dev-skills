# Denetçi Kaydı

son_denetim: 2026-12-23
bilgi_sürümü: 2026-12-23
kademe: T0

## Açık Bulgular
- [P4/HARİCİ] Second Brain Vault (`open-items.md` hâlâ 2026-12-22 / 26 açık iş ve `stack`/`topoloji` alanı tanımsız; `sources/` 2026-12-23'te tazelendi, 56 belge). Kod ajanı Vault'a yazamadığı için Kütüphaneci / profil güncellemesi gerekir.
- [P5/BEKLİYOR] `denetci/references/kaynaklar.md` içindeki `S4, S5, S7, S8, S9` ve spesifik oran iddiaları (`+%55`, `+%11`, `+%23`) birincil doğrulama bekliyor (`dogrulama: bekliyor`).

## Kararlar
- 2026-12-22 [P1, P3, P6] `db-migration-enforcement.md`, `api-documentation-enforcement.md` ve `project-brief-maintenance.md` şablon/örnek blokları `.agent/references/rules/` altına taşınarak kurallar yalınlaştırıldı (sıfır kapı/değişmez kaybı).
- 2026-12-22 [P2] Yaşayan kullanıcı hedefi dokümanı `docs/USER_INTENT.md` ve repo yüzey haritası `FEATURE_MAP.md` oluşturuldu.
- 2026-12-22 [P5] `delivery.py` içine `LOCAL_ONLY_REL_PATHS` (`plans/acceptance-contract.json` sızıntı engeli) ve `--verify` ilerleme/süre çıktısı eklendi.
- 2026-12-15 [P1, P4, P6] `GSW-FEAT-032` Council K1–K5: 9 ince wrapper konsolide (`53→45`), `check_excuse_comments.py` mekanik kilidi, 3-kademeli hibrit denetçi (`T0→T1→T2`), tip-uyarlamalı `FEATURE_MAP`, Hermes `SOUL.md` (`raw/literatur/` sınırı, kardeş takip `SB-FEAT-040`).

## Kapananlar
- 2026-12-22 [P3] `check_feature_map.py` CLI `--scan-drift` bayrağı ve birim testi eklendi (`fa_engine.discovery` köprüsü + boş fallback).
- 2026-12-22 [P6] `.agent/AGENTS.md` ve en büyük 3 kural dosyası (`db-migration`, `api-doc`, `project-brief`) budandı; sabit bağlam tavan altında nefes aldı.
- 2026-12-22 [P3] `PRODUCT.md` `GSW-ARCH-008` sıcak nokta listesine `council_merger.py`, `design_system.py`, `frontend.py` ve `diagram-design/scripts/*` eklendi.
- 2026-12-15 [P1] `check_excuse_comments.py` varsayılan akışı hem unstaged hem `--cached` staged diff tarayacak şekilde sertleştirildi.
- 2026-12-15 [P4] `external_audit.py` başarılı yanıt maskelemesine özel anahtar tam-eşleşme `.replace(api_key, "[REDACTED]")` eklendi.
- 2026-12-15 [P6] Her-tur sabit bağlam `40562B → 29998B (−26.0%)`, `rules/` `245592B → 140656B (−42.7%)`, vurgu `265 → 81 (−69.4%)`, 119 vakalı routing regresyonu PASS.
