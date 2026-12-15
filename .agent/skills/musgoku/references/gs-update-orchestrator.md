# Goku Skillset Güncelleme Orkestratörü (`/gs-update`, `/goku-skills-update`)

`musgoku` skill'inin sıfır-şişkinlik (zero-bloat) ve `## Proje Bazlı Ek Kurallar` korumalı güncelleme akışıdır.

## 1. Kapsam Seçimi (Önce Sor)
1. **[1] Mevcut Workspace:** `npx goku-dev-skills update` (uzaktan `--remote`, önizleme `--check`). Yalnız kurulu skill'leri günceller, proje kural bloğunu korur.
2. **[2] Global Dağıtım (Targets):** `npx goku-dev-skills update --global` (veya kaynak depodaki `delivery.py` motoru ile `--dry-run` sonrası onaylı dağıtım).
3. **[3] Topyekûn (Workspace + Global):** `python .agent/skills/musgoku/scripts/run_all_gates.py` + `npx goku-dev-skills update --global`.

## 2. Doğrulama & Rapor
```bash
python .agent/skills/musgoku/scripts/rules_gates.py --strict
python .agent/skills/musgoku/scripts/run_all_gates.py
```
Çıktı raporunda kapsam, güncelleme modu, güncellenen varlık sayısı, `## Proje Bazlı Ek Kurallar` koruması ve kapı sonuçları yer alır.
