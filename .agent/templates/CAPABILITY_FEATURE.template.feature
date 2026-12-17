# @testunex-meta:start
# flow_id: <DOM>-01
# domain: <domain>
# risk: P0
# roles: ["standard_user"]
# routes: ["/dashboard"]
# modals: ["ItemCreateModal", "DeleteConfirmModal"]
# controls_must_be_alive: ["btn-new-item", "btn-delete-item"]
# endpoints: ["GET /api/items", "POST /api/items", "DELETE /api/items/:id"]
# db_assertion:
#   mode: none
#   entity: items
# ui_states_required: ["loading", "empty", "populated", "error", "responsive_390px"]
# @testunex-meta:end

@flow:<DOM>-01 @domain:<domain> @p0 @layer:e2e @layer:api @layer:uat
Feature: <Özellik Adı ve İş Amacı>
  <Kısa bağlam açıklaması; happy path, negatif validasyon, modal yaşam döngüsü, kalıcılık ve UX kurallarını kapsar.>

  Background:
    Given "standard_user" kullanıcısı "runId" ile izole edilmiş çalışma alanındadır
    And kullanıcı "/dashboard" sayfasındadır

  @uat @ui-5-states @empty-state
  Scenario: Kayıt yokken anlamlı boş durum (Empty State) gösterimi
    Then liste alanında boş durum mesajı görünür olmalıdır
    And boş durum içinde çalışır bir birincil CTA aksiyon butonu bulunmalıdır
    And sayfada console error veya 4xx/5xx network hatası oluşmamalıdır

  @crud @persistence @double-submit
  Scenario: Yeni kayıt oluşturma, çift tıklama koruması ve Hard Reload kalıcılığı
    When kullanıcı "btn-new-item" butonuna tıklar
    Then "ItemCreateModal" açılmalıdır
    When kullanıcı başlık alanına "Testunex Kayıt {{runId}} ğüşıöçĞÜŞİÖÇ" yazar
    And kullanıcı kaydet butonuna ardışık çift tıklar
    Then kaydetme sırasında buton disabled durumuna geçmeli ve yalnızca 1 adet "POST /api/items" isteği gitmelidir
    And "POST /api/items" isteği HTTP 201 dönmelidir
    When sayfa zorla yenilenir (hard reload)
    Then listede "Testunex Kayıt {{runId}} ğüşıöçĞÜŞİÖÇ" kaydı görünmelidir
    And bağımsız "GET /api/items" çağrısı kaydı doğrulamalıdır

  @modal-lifecycle @validation @edge-case
  Scenario: Modal validasyonu, ESC/dışa tıklama ile kapanma ve state sıfırlama
    When kullanıcı "btn-new-item" butonuna tıklar
    And zorunlu alanı boş bırakıp kaydet butonuna tıklar
    Then "POST /api/items" isteği gönderilmemelidir
    And alan bazlı doğrulama hatası görünür olmalıdır
    When kullanıcı taslak metin yazar ve "Escape" tuşuna basar
    Then "ItemCreateModal" kapanmalıdır
    When kullanıcı "btn-new-item" butonuna tekrar tıklar
    Then form alanları boş olarak sıfırlanmış olmalıdır

  @api @security @idor
  Scenario Outline: Yetkisiz erişim ve sınır değer API sözleşmesi
    When "<actor>" kullanıcısı "<method>" "<endpoint>" isteğini "<payload>" ile çağırır
    Then HTTP yanıt kodu <expected_status> olmalıdır

    Examples:
      | actor         | method | endpoint             | payload          | expected_status |
      | anonymous     | GET    | /api/items           | {}               | 401             |
      | standard_user | POST   | /api/items           | {"title": ""}    | 422             |
      | other_user    | DELETE | /api/items/:owner_id | {}               | 403             |

  @uat @ui-5-states @responsive @error-state
  Scenario: 390px mobil görünüm ve sunucu hatası (500) dayanıklılığı
    Given tarayıcı viewport boyutu 390x844 olarak ayarlanmıştır
    When kullanıcı "btn-new-item" butonuna tıklar
    Then yatay kaydırma taşması (horizontal overflow) 0 piksel olmalıdır
    When "POST /api/items" yanıtı HTTP 500 olarak simüle edilip form gönderilir
    Then uygulama beyaz ekrana düşmemeli ve anlaşılır hata bildirimi göstermelidir
