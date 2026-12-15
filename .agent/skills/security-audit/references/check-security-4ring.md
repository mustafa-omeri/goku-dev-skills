# Check Security — 4 Halkalı Güvenlik Protokolü (`/check-security`)

`security-audit` skill'inin hızlı orkestrasyon ve public-form kalkan referansıdır.

## 4 Halkalı Denetim
1. **Halka 1 (İstemci & XSS):** `innerHTML`, `dangerouslySetInnerHTML`, `eval()`, `javascript:` şeması, güvensiz `iframe`, `localStorage`/konsol PII sızıntısı.
2. **Halka 2 (Public Form 6 Katmanlı Kalkan):** Herkese açık formlarda: (1) Context Binding (`event_id`/`tenant_id`), (2) Honeypot, (3) Turnstile/Captcha Challenge, (4) Rate Limiting, (5) Zod/Bean Validation & Input Sanitization, (6) Blind Insert RLS (`SELECT`/`UPDATE`/`DELETE` kapalı).
3. **Halka 3 (Backend, DB & AuthZ/RLS):** PostgreSQL/Supabase RLS, kiracı izolasyonu (`tenant_id`/`user_id`), parametrik sorgu, IDOR/BOLA denetimi.
4. **Halka 4 (Secret & Env Sızıntısı):** İstemci bundle (`VITE_*`, `NEXT_PUBLIC_*`) veya git çalışma ağacında `service_role`, `SECRET_KEY`, DB parolası sızıntısı.

```bash
python .agent/skills/prelaunch-audit/scripts/security_checker.py --dir .
python .agent/skills/musgoku/scripts/run_all_gates.py
```

## Standart Karne
```markdown
### 🛡️ CHECK-SECURITY: GÜVENLİK DENETİM KARNESİ
- **Halka 1 (İstemci & XSS):** [✅ Temiz / ❌ Bulgu]
- **Halka 2 (Public Form 6 Katmanlı Kalkan):** [✅ Tam Uyumlu / ➖ Kapsam Dışı / ❌ Eksik Katman: ...]
- **Halka 3 (Yetkilendirme, IDOR & DB RLS):** [✅ Temiz / ❌ Bulgu]
- **Halka 4 (Secret & Env Sızıntısı):** [✅ Temiz / ❌ Bulgu]
- **Kritik Bulgular ve Onarım Önerileri:** [CRITICAL/HIGH/MEDIUM ve dosya:satır]
```
