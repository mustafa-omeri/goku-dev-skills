# Fix-Bug Kapanış & Standart Rapor (`/fix-bug`)

`diagnosing-bugs` skill'inin kapanış disiplini ve rapor şablonudur.

## Aşama 7 — Sıradaki İşe Dönüş & Commit Teklifi (Zero-Amnesia)
- Araya giren defect çözüldüğünde pasif bekleme; `HANDOFF.md` §3 Canlı Görev Panosundaki sıradaki açık işi (`🎯 1. ⏭️ [ID - İş]`) hatırlat.
- Çalışma ağacında değişiklik varsa commit mesajı, tag ve tek-tuş kapanış menüsü sun.

```bash
python .agent/skills/musgoku/scripts/run_all_gates.py
```

## Standart Çıktı Raporu
```markdown
### 🐛 FIX-BUG: KÖK NEDEN VE CERRAHİ ONARIM RAPORU
- **Semptom / Gözlenen Hata:** [...]
- **Kırmızı Döngü Kanıtı (Önce):** `[Test/Komut]` → `FAIL`
- **Kök Neden (Root Cause):** [...]
- **Cerrahi Çözüm & Değişen Dosyalar:** [...]
- **Yeşil Döngü & Regresyon Kanıtı (Sonra):** `[Test/Komut]` → `PASS` · `run_all_gates.py` → `[OK]`
- **Bilgi Tabanı Kaydı:** `knowledge-base.md` (`Meta: type=fix · source=<user|agent|audit> · scope=project · lock=test` + `Kaynak:`) ve `HANDOFF.md` güncellendi.
- **Sıradaki İş (Canlı Pano):** [🎯 1. ⏭️ ...]
```
