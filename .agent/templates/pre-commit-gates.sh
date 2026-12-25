#!/usr/bin/env sh
# Goku Dev Skills — Deterministic Pre-Commit Documentation & Graph Freshness Guard
# Installs cleanly as `.git/hooks/pre-commit` or `.husky/pre-commit` via `npx goku-dev-skills install-hooks`.

if [ -f ".agent/skills/musgoku/scripts/check_no_local_paths.py" ]; then
  python .agent/skills/musgoku/scripts/check_no_local_paths.py --staged || {
    echo "[PRE-COMMIT FAIL] Kisisel lokal path veya .mcp.json/DEV_BRIEF.md sizintisi tespit edildi."
    echo "  .mcp.json ve DEV_BRIEF.md dosyalarini .gitignore'a ekleyin; mutlak yollari placeholder ile degistirin."
    exit 1
  }
fi

if [ -f ".agent/skills/test-spec-generator/scripts/check_capability_map.py" ]; then
  python .agent/skills/test-spec-generator/scripts/check_capability_map.py --check || {
    echo "[PRE-COMMIT FAIL] CAPABILITY_MAP.md bayat veya eksik. Yenilemek icin:"
    echo "  python .agent/skills/test-spec-generator/scripts/check_capability_map.py --sync"
    exit 1
  }
fi

if [ -f ".agent/skills/musgoku/scripts/check_prd_sync.py" ]; then
  python .agent/skills/musgoku/scripts/check_prd_sync.py --strict || {
    echo "[PRE-COMMIT FAIL] Kod degisimi sonrasi PRD guncellenmedi (`PRODUCT.md` / `docs/*prd*.md` veya `[PRD-NO-CHANGE: gerekce]`)."
    exit 1
  }
fi
