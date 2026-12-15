# Handoff Session Continuity — Detay Referansı

Ana kural: [`.agent/rules/handoff-session-continuity.md`](../../rules/handoff-session-continuity.md).

## 1. Kurumsal ID Standardı & RTM
- Her iş `[DOM]-[TIP]-[NO]` sabit kimliğini taşır (`KS-US-039`, `GSW-FEAT-032`). Faz/versiyon ID'ye kodlanmaz; yalnız metadata sütunları güncellenir.
- Devir raporunda keyfi `A/B/C` maddeleri türetilmez; her madde sabit ID referansı taşır. İptal edilen gereksinim silinmez (`Deprecated`/`Deferred`).
- Sprint bitişi ≠ proje bitişi; tamamlanan işler `§1 Yapılanlar` altına taşınır, `§3 Sıradaki` bölümünde bırakılmaz.

## 2. Sıfır-Buharlaşma & Zero-Amnesia
- Sözlü hafıza vaadi ("aklımda", "unutmam") yasaktır; kanıt diskteki dosya ve satır aralığıdır (`HANDOFF.md#L...`).
- Plan onaylandığında koda dokunmadan `archive_plan.py` ile `docs/plans/` altına alınır ve tüm maddeler `HANDOFF.md` §3'e mühürlenir. Araya giren hotfix en üste alınır, master plan maddeleri silinmez.
- Defect/hotfix bittiğinde pasif beklenmez: sıradaki 1 numaralı iş (`🎯 1. ⏭️`) hatırlatılır ve commit teklifi sunulur.

## 3. Çapraz-Proje (Kardeş Uygulama) Protokolü
- Plan kardeş uygulamayı etkiliyorsa dizin fark etmeksizin:
  `python .agent/skills/musgoku/scripts/sync_sibling_handoff.py --sibling-root <kardeş-yol> --source-root . --plan <plan-yolu> --task-id <ID> --task-title "<Başlık>" --summary "<Özet>"`
- Aynı dizinde (`SAME_AGENT_ALLOWED`) mevcut ajan devam edebilir; farklı dizinde (`ASK_USER_PREFER_SIBLING_AGENT`) kardeş projenin kendi kod ajanına öncelik verilir ve koda dokunmadan kullanıcıya sorulur.

## 4. Mükerrer Dosya Reddi Mesajı
Kullanıcı `TASK.md`/`TODO.md` açılmasını isterse: *"Görev takibini tek kaynakta (`HANDOFF.md` §3) tutuyoruz; mükerrer dosya bağlamı böler. Anlık durumu doğrudan `HANDOFF.md` üzerinden takip ediyorum."* Mevcut artık dosyalar `HANDOFF.md`'ye taşınıp silinmesi önerilir.
