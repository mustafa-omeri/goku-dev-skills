# Prelaunch Deployment Bridge (`/prelaunch`) & Mevzuat Güncelleme (`/prelaunch-update`)

## 1. Deployment Bridge (GO Kararı Sonrası)
- 20 maddelik denetimde özel hata/bakım sayfaları (`404`, `500`, `503`), yasal/gizlilik, SEO, WCAG 2.2 ve güvenlik başlıkları `python .agent/skills/prelaunch-audit/scripts/prelaunch_checker.py` ile doğrulanır.
- Karar **`GO`** çıktığında kullanıcıya `/deploy-plan` (`deployment-architect`) ile hedef ortam dağıtım planı oluşturma daveti sunulur.

## 2. Mevzuat & Platform Kuralları Güncelleme (`/prelaunch-update`)
1. Resmi veri kaynakları ve güncel KVKK/GDPR idari para cezası limitlerini tara.
2. `python .agent/skills/prelaunch-audit/scripts/prelaunch_updater.py --check` ve gerekirse `--generate-prompt` ile referans dokümanlarını senkronize et.
