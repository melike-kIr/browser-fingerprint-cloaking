# MITRE ATT&CK Teknik Analizi
## Masquerading: Browser Fingerprint (T1036.012)
 
---
 
## 1. Teknik Künyesi
 
| Alan | Değer |
|---|---|
| **Teknik ID** | T1036.012 |
| **Teknik Adı** | Browser Fingerprint |
| **Üst Teknik** | T1036 – Masquerading |
| **Taktik** | Stealth / Defense Evasion |
| **Platformlar** | Linux, Windows, macOS |
| **ATT&CK Sürümü** | v19.1 (Version 2.0) |
| **Oluşturulma / Güncelleme** | 22 Eylül 2025 / 12 Mayıs 2026 |
 
---
 
## 2. Teknik Açıklaması
 
Saldırganlar; işletim sistemi, sistem dili, platform, User-Agent dizgisi, ekran çözünürlüğü ve zaman dilimi gibi **tarayıcı ve sistem özelliklerini taklit ederek** meşru trafiğe karışmaya çalışabilir. Bu bilgiyi iki yolla elde ederler: (a) sistem bilgisi keşfi (System Information Discovery) veya (b) kullanıcıların **saldırgan kontrolündeki web sitelerine** yönlendirilmesi. Toplanan bilgi, savunma mekanizmalarını atlatacak şekilde web trafiğinin biçimlendirilmesinde kullanılır.
 
Teknik, **basit User-Agent değişiminden** tam **TLS şifre takımı taklidine ve JavaScript API manipülasyonuna** kadar uzanan bir yelpazeyi kapsar. ATT&CK'e, tek bir alanı değiştirmek yerine meşru tarayıcı kimliğini bütünüyle taklit etmeye yatırım yapan saldırganları tanımlamak için eklenmiştir.
 
---
 
## 3. Tekniğin Bu Projede Uygulanışı
 
Projede **saldırgan = cloaking sunucusu**, **savunan = güvenlik tarayıcısıdır**. Teknik iki yönüyle de görünür:
 
**(a) Saldırgan / sunucu tarafı — cloaking (BİRİNCİL ÖRNEK).**
Saldırgan kontrolündeki sunucu, ziyaretçinin parmak izine bakarak güvenlik analistini/tarayıcısını tespit eder ve ona kendini **zararsız bir sayfa gibi maskeler** (decoy); gerçek kurbana ise payload'u gösterir. Böylece otomatik analiz sayfayı "temiz" raporlar (False Negative). Bu, MITRE'nin resmi tanımındaki **"kullanıcıların saldırgan kontrolündeki web sitelerine yönlendirilerek parmak izlerinin toplanması"** yönünün birebir karşılığıdır ve T1036'nın temel fikrine (artifact'i güvenlik araçlarına benign göstermek) oturur. Bu yüzden raporda T1036.012'nin **birincil örneği cloaking sunucusudur.**
 
**(b) Savunan / istemci tarafı — browser spoofing (savunma amaçlı).**
Sertleştirilmiş tarayıcı (`stealth_client`), `navigator.webdriver` bayrağını gizleyip gerçekçi eklenti/dil ve WebGL değerleri sunarak **kendini meşru bir kullanıcı gibi gösterir.** Bu da tekniğin "tarayıcı özelliklerini taklit ederek meşru trafiğe karışma" yönüne örnektir; ancak burada amaç **saldırmak değil, cloak'ı delip sunucunun gerçek yüzünü görmektir** (blue-team kullanımı). Aynı teknik, saldırı ve savunma bağlamında simetrik biçimde kullanılabilir.
 
**T1497.001 ilişkisi.** Sunucunun ziyaretçiyi analist/sandbox olarak ayıklaması (WebGL yazılımsal render, webdriver, permission tutarsızlığı) **T1497.001 (System Checks)** ile örtüşür; bu, cloaking kararının teknik temelini oluşturur.
 
---
 
## 4. Gerçek Dünya Prosedür Örneği
 
| ID | Yazılım | Davranış |
|---|---|---|
| **S0512** | FatDuke | Ele geçirdiği kullanıcının trafiğini taklit etmek için, kurulu tarayıcıyla **aynı User-Agent'ı** kullanmıştır. |
 
FatDuke, APT29 (Cozy Bear) ile ilişkilendirilen bir arka kapıdır; bu örnek, tekniğin gerçek saldırılarda aktif olarak kullanıldığını gösterir.
 
---
 
## 5. Destekleyici Teknik
 
| ID | Ad | İlişki |
|---|---|---|
| **T1497.001** | Virtualization/Sandbox Evasion: System Checks | Parmak izinden analist/sandbox tespiti (WebGL yazılımsal render, webdriver, permission tutarsızlığı) bu teknikle örtüşür. |
 
---
 
## 6. Ek Taksonomi Referansı
 
- **CAPEC-472 – Browser Fingerprinting:** MITRE'nin saldırı kalıpları (CAPEC) taksonomisinde, web tabanlı saldırılar için tarayıcı bilgisi toplamayı tanımlayan kalıp. ATT&CK tekniği T1036.012 ile birlikte referans verilebilir.
---
 
## 7. Güncel Tehdit Durumu
 
Fingerprint tabanlı cloaking, günümüz phishing ekosisteminin standart savunma-atlatma katmanıdır. 2026'da raporlanan **Blacksite** AiTM phishing kiti, **Cloaked.gg** adlı cloaking servisiyle birlikte satılmakta; tarayıcılara decoy içerik sunup gerçek hedefleri canlı phishing sayfasına yönlendirmektedir. Bu nedenle otomatik tarayıcıların verdiği "temiz URL" sonucu, güvenli değil **sonuçsuz** kabul edilmelidir.
 
---
 
## Kaynaklar
1. MITRE ATT&CK, *Masquerading: Browser Fingerprint (T1036.012)*, v19.1.
2. MITRE ATT&CK, *Virtualization/Sandbox Evasion: System Checks (T1497.001)*.
3. MITRE CAPEC-472, *Browser Fingerprinting*.
4. Abnormal Security, *Blacksite: New AiTM Phishing Kit Evades URL Scanners via Cloaked.gg*, 2026.
 