# Tarayıcı Parmak İzi ile Cloaking: MITRE ATT&CK Masquerading (T1036.012) Tekniğinin Uygulanması ve Ona Karşı Savunma
### TBL462 –  Web Uygulama Güvenliği 
 
---
 
## 0. Kurulum ve Çalıştırma

> ⚠️ Tüm bileşenler **yalnızca localhost'ta, lab amaçlı** çalışır. Payload tarafı bilinçli olarak zararsız bir yer tutucudur.

```bash
# 1) Bağımlılıklar
pip install -r requirements.txt
playwright install chromium        # yalnızca stealth_client.py için

# 2) Cloaking sunucularını (SALDIRGAN) ayrı terminallerde başlat
python server_defense/open_server.py  # zayıf cloaker  -> http://127.0.0.1:3001
python server_defense/app.py          # güçlü cloaker  -> http://127.0.0.1:3000

# 3) Güvenlik tarayıcılarını (SAVUNAN) çalıştır (hedef = incelenen cloaker)
python scanner/naive_request.py   http://127.0.0.1:3001   # naif tarama (kolay kanar)
python scanner/header_spoofed.py  http://127.0.0.1:3001   # zayıf cloaker'ı deler
python scanner/header_spoofed.py  http://127.0.0.1:3000   # güçlü cloaker'ı DELEMEZ (FN)
python scanner/stealth_client.py  http://127.0.0.1:3000   # güçlü cloaker'ı bile deler
```

Gerçek kurban deneyimini görmek için `http://127.0.0.1:3000` adresini normal bir tarayıcıda aç; sayfadaki **karar paneli** skoru ve tetiklenen sinyalleri gösterir.

---
 
## 1. Özet
 
Bu projede, MITRE ATT&CK çerçevesinde **Defense Evasion (Savunma Atlatma)** taktiği altındaki **Masquerading: Browser Fingerprint (T1036.012)** tekniği ele alınmıştır. Teknik, web ortamında **tarayıcı parmak izi (browser fingerprinting)** ile hayata geçirilmiştir: **saldırgan kontrolündeki bir web sunucusu**, ziyaretçinin parmak izine bakarak onu *gerçek kullanıcı (kurban)* veya *güvenlik analisti/tarayıcı* olarak sınıflandırır ve buna göre **farklı içerik** sunar (cloaking). Bir güvenlik tarayıcısı geldiğinde sunucu kendini zararsız bir sayfa gibi **maskeleyerek** otomatik analizden gizli kalır; gerçek kurbana ise asıl zararlı içeriği gösterir.

**Roller (bu projenin ekseni):**

| Taraf | Kim | Amaç |
|---|---|---|
| **Saldırgan** | **Cloaking sunucusu** (`open_server.py`, `app.py`) | Güvenlik tarayıcısını parmak izinden ayıklayıp ona **decoy** göstererek analizden **gizli kalmak** (T1036.012). |
| **Savunan** | **Güvenlik tarayıcısı** (`scanner/` altındaki istemciler) | Cloak'ı **delip** sunucunun gerçek yüzünü görmek; böylece kötücül siteyi doğru etiketleyip kullanıcıyı korumak. |

Bu çalışmanın temel sorusu: **"Cloaking yapan bir siteden bir güvenlik tarayıcısı (dolayısıyla son kullanıcı) nasıl korunur?"**

Çalışma, slayttaki **"önce güvensiz uygulama → saldırı/atlatma senaryosu → sonra güvenli uygulama"** akışını savunan taraf üzerinden izler: (1) cloaking'e **kolayca kanan** naif bir tarayıcı (güvensiz durum), (2) cloaking sunucusunun bu tarayıcıyı aldatması (atlatma senaryosu), (3) gerçek tarayıcı sürerek ve çok-profilli karşılaştırma yaparak cloak'ı **delen** sertleştirilmiş tarayıcı (güvenli durum) ve sistem seviyesi önlemler.

> **Verdict sözlüğü (savunan gözüyle).** Sunucu her ziyaretçiye `ANALYST` veya `VICTIM` damgası verir:
> - Tarayıcı **ANALYST** alırsa → cloaker onu yakaladı → yalnızca **decoy** gördü → siteyi yanlışlıkla "temiz" raporlar = **False Negative** (savunan kaybeder).
> - Tarayıcı **VICTIM** alırsa → cloaker onu gerçek kullanıcı sandı → **gerçek payload**'u gördü → kötücül içeriği tespit etti = **başarı**.
> - Gerçek kurban daima **VICTIM** alır (saldırıya maruz kalır) — cloaking'i tehlikeli kılan tam olarak budur.
 
---
 
## 2. Teknik Seçimi ve MITRE ATT&CK Eşleştirmesi
 
| Öğe | Değer |
|---|---|
| **Taktik** | Defense Evasion (Stealth) |
| **Birincil Teknik** | **T1036.012 – Masquerading: Browser Fingerprint** |
| **Üst Teknik** | T1036 – Masquerading |
| **Destekleyici Teknik** | T1497.001 – Virtualization/Sandbox Evasion: System Checks |
| **Gerçek Vaka** | S0512 – FatDuke (kurban User-Agent'ını taklit eden APT29 arka kapısı) |
| **ATT&CK Sürümü** | v19.1 (Version 2.0) |
 
T1036.012, tarayıcı özelliklerini (OS, dil, platform, User-Agent, çözünürlük, zaman dilimi) taklit ederek meşru trafiğe karışmayı tanımlar. Resmi tanım tekniğin **iki yönünü** de kapsar: (a) **saldırgan kontrolündeki web sitelerinin ziyaretçi parmak izi toplaması** ve (b) saldırganın tarayıcı özelliklerini taklit etmesi. Bu projenin ekseni olan **cloaking sunucusu doğrudan (a) yönüne oturur** ve tekniğin **birincil örneğidir**; ziyaretçiyi analist/sandbox olarak ayıklaması yönüyle de **T1497.001 (System Checks)** ile örtüşür. Savunan tarafın `stealth_client`'ı ise (b)'deki tarayıcı taklidini **savunma amaçlı** (cloak'ı delmek için) kullanır. Ayrıntılı teknik analiz için `mitre_analysis.md`'ye bakınız.
 
---
 
## 3. Fingerprinting: Toplanan Sinyaller ve Yöntemler
 
Parmak izi toplama, ziyaretçinin tarayıcısında çalışan `fingerprint.js` ile yapılır (tarayıcı API'leri yalnızca JavaScript ile erişilebildiği için bu katman zorunlu olarak JS'tir). Bu betik **saldırgan sunucunun** cloaking motorunun bir parçasıdır: ziyaretçinin gerçek kullanıcı mı yoksa güvenlik tarayıcısı mı olduğunu kestirmeye yarayan sinyalleri toplar.
 
| Sinyal | Yöntem | Amaç |
|---|---|---|
| `navigator.webdriver` | Navigator/otomasyon | Selenium/Puppeteer bayrağı |
| `userAgent` | User-Agent fingerprinting | Bot imzası |
| `webglVendor/Renderer` | WebGL fingerprinting | Yazılımsal render → VM/sandbox |
| `permissionMismatch` | Permissions API davranışı | Headless tutarsızlığı |
| `hasChromeObject` | Navigator tutarlılık | Sahte Chrome tespiti |
| `pluginCount` | Plugin enumeration | Bot göstergesi |
| `languages` | Dil fingerprinting | Bot göstergesi |
| `hardwareConcurrency` | Donanım fingerprinting | Sandbox göstergesi |
| `screen`, `devicePixelRatio` | Ekran fingerprinting | Anormal ekran = headless |
| `canvasHash` | Canvas fingerprinting | Cihaz kimliği |
 
Bu sinyaller iki gruba ayrılır: **kimliklendirme** (canvas, WebGL — "bu hangi cihaz?") ve **bot/sandbox tespiti** (webdriver, WebGL renderer, permission — "bu gerçek insan mı?"). Cloaking senaryosunda ağırlıklı olarak **ikinci grup** kullanılır; çünkü saldırganın amacı kurbanı tanımak değil, **analisti ayıklamaktır**. Savunan taraf da tam bu sinyalleri **tutarlı** üretmek zorundadır: cloak'ı delmek, bu kontrolleri tek tek geçmek demektir.
 
---
 
## 4. Sistem Mimarisi
 
```
[Ziyaretçi tarayıcısı]
    └─ fingerprint.js (JS)  →  sinyalleri toplar
            │  POST /evaluate
            ▼
[CLOAKING SUNUCUSU (saldırgan)]  →  karar: ANALYST mı VICTIM mi?
            ├─ ANALYST (tarayıcı sanılan) → decoy (zararsız)   ← Masquerading
            └─ VICTIM  (kurban sanılan)   → payload (gerçek içerik)

İki cloaker sürümü (saldırgan sofistikasyonu):
  open_server.py (3001) = ZAYIF cloaker (yalnızca User-Agent kontrolü)
  app.py         (3000) = GÜÇLÜ cloaker (tam parmak izi kontrolü, SOLID)
 
[scanner/ — güvenlik tarayıcıları (savunan)]
  naive_request · header_spoofed · stealth_client   (artan yetenek)
```
 
**Önemli tasarım kararı:** Sınıflandırma kararı **sunucu tarafında** verilir. Böylece tarayıcı "view-source" ile iki içerik varyantını birden göremez — cloaking'in gizliliğini (stealth) sağlayan şey budur ve savunan tarafın işini zorlaştırır.
 
### 4.1 Cloaking Motorunun Tasarımı (SOLID)
Güçlü cloaker `app.py`, her tespit kuralını ayrı bir sınıf olarak modeller (`DetectionRule` arayüzü + `WebdriverRule`, `UserAgentBotRule`, `WebGLRenderRule`, `PermissionMismatchRule`, `ChromeObjectRule`, `EnvironmentAnomalyRule`). `CloakingService` kuralları çalıştırıp toplam "analist skorunu" eşikle (threshold = 3) karşılaştırır. Bu yapı **Open/Closed** ilkesine uygundur: yeni bir sinyal, yeni bir kural sınıfı eklenerek desteklenebilir (örn. ileride `TLSFingerprintRule`). Etkin kurallar ve eşik, koda gömülü değil `rules.json` **kayıt defterinden** okunur; böylece bir kural, `create_app` hiç değiştirilmeden açılıp kapatılabilir (dosya yoksa güvenli şekilde tüm kurallara dönülür). Her kural sınıfı bir `RULE_ID` taşır ve bu id ile JSON'daki girdisine eşlenir.

> Not: Burada SOLID ile sertleştirilen şey **saldırganın cloaking yeteneğidir**; amaç, savunan tarafın karşısına *gerçekçi ve güçlü* bir rakip koyup savunmanın gerçekten delip delemediğini dürüstçe ölçmektir.
 
---
 
## 5. Aşama 1 — Güvensiz Durum: Naif Tarayıcı (`scanner/naive_request.py`)
 
**Zafiyet (savunan tarafta):** Naif tarayıcı, siteye düz bir HTTP GET atar ve dönen yanıta **olduğu gibi güvenir**. JavaScript çalıştıramaz, parmak izi sinyali üretemez; üstelik User-Agent'ı `python-requests/...` der.

**Sonuç:** Cloaker onu anında tarayıcı/bot olarak tanır, `ANALYST` damgalar ve yalnızca **decoy** gösterir. Tarayıcı siteyi "temiz" sanır → **False Negative**. Gerçek kurban ise aynı anda gerçek payload'u alır.

**Kök neden:** Savunan taraf, potansiyel olarak cloaking yapan bir sunucunun **tek bir ziyaretteki yanıtına** güvenmiştir — "gördüğüm sayfa gerçek sayfadır" varsayımı. Bu, cloaking'in tam da sömürdüğü güven hatasıdır.
 
---
 
## 6. Aşama 2 — Atlatma Senaryosu (Saldırgan Nasıl "Gizli" Kalır)
 
Savunan taraf, artan yetenekte üç tarayıcı sürümüyle cloaker'ı delmeye çalışır; amaç `VICTIM` damgası alıp sunucunun **gerçek yüzünü (payload)** görmektir.
 
| Tarayıcı (savunan) | Yöntem | JS çalıştırır? |
|---|---|:---:|
| `naive_request.py` | Düz HTTP (requests) | ❌ |
| `header_spoofed.py` | Sahte Chrome User-Agent | ❌ |
| `stealth_client.py` | Gerçek Chromium + tutarlı fingerprint | ✅ |
 
**Sofistikasyon merdiveni:** `naive_request` hiçbir kılık denemez → `header_spoofed` User-Agent'ı gerçekçi yapar ama JS sinyalleri hâlâ eksiktir → `stealth_client` gerçek tarayıcı sürüp tüm sinyalleri tutarlı üretir. **Kritik gözlem:** `header_spoofed`, **zayıf cloaker'ın** tek kontrolünü (UA) geçerek cloak'ı deler; ama **güçlü cloaker** JS sinyallerinin eksikliğinden onu yine yakalar (gizli kalmayı başarır).
 
### 6.1 Sertleştirilmiş Tarayıcının (stealth) Çalışma Mantığı
`stealth_client.py`, Playwright ile gerçek Chromium sürer ve sayfa yüklenmeden önce, gerçek bir kullanıcı gibi görünmek için tutarlı fingerprint değerleri enjekte eder. Her yama, cloaker'ın bir tespit kuralını **etkisiz bırakır** (yani savunanın karşı-hamlesidir):
 
| Cloaker kuralı (saldırgan) | Tarayıcının karşı-yaması (savunan) |
|---|---|
| `WebdriverRule` | `navigator.webdriver → false` |
| `EnvironmentAnomalyRule` | gerçekçi `languages` ve `plugins` |
| `ChromeObjectRule` | `window.chrome` enjekte |
| `PermissionMismatchRule` | `permissions.query` tutarlı döndürülür |
| `WebGLRenderRule` | `UNMASKED_RENDERER` gerçek GPU adıyla verilir |
| `UserAgentBotRule` | `Headless` içermeyen gerçek UA |

Bu, savunan tarafın neden pahalıya mal olduğunu da gösterir: güçlü bir cloaker'ı delmek için **gerçek bir tarayıcı sürmek ve tüm sinyalleri tutarlı tutmak** gerekir — düz bir HTTP isteği yetmez.
 
---
 
## 7. Aşama 3 — Güvenli Durum: Sertleştirilmiş Tarayıcı + Çok-Profilli Tespit
 
**İyileştirme (savunan taraf için "secure coding").** Güvenli tarayıcı, "tek ziyaretteki yanıta güven" hatasını iki şekilde giderir:

1. **Gerçek tarayıcıyla görüntüleme (`stealth_client.py`).** JS'i gerçek bir Chromium'da çalıştırıp fingerprint'i tutarlı sunar; böylece güçlü cloaker'ı bile deler ve sitenin gerçek yüzünü (payload) görür. Artık `ANALYST` damgası yiyip körleşmez.
2. **Çok-profilli karşılaştırma (diff) — asıl koruyucu ilke.** Site **iki farklı profille** ziyaret edilir (kaba bot profili + insanlaştırılmış gerçek-tarayıcı profili) ve yanıtlar karşılaştırılır. İçerik **farklıysa** cloaking yüksek güvenle tespit edilir; çünkü dürüst bir site aynı URL'yi herkese aynı gösterir. Bu yöntem, saldırganın hangi sinyali taklit ettiğinden bağımsız çalışır.

**Sonuç:** Naif tarayıcı güçlü cloaker karşısında körken (False Negative), sertleştirilmiş tarayıcı + diff yaklaşımı cloaking'i hem **deler** hem de **pozitif olarak tespit eder**. "Temiz görünen URL", artık "güvenli" değil **incelenmesi gereken** kabul edilir.
 
---
 
## 8. Akış Şeması (Savunan Taraf Gözüyle)
 
```mermaid
flowchart TD
    A[Guvenlik tarayicisi siteyi ziyaret eder] --> B[fingerprint.js sinyalleri toplar]
    B --> C[/evaluate'e POST/]
    C --> D{Cloaker: skor >= 3 mu?}
    D -- Evet: tarayici sanildi --> E["Zararsiz DECOY<br/>ANALYST"]
    D -- Hayir: kullanici sanildi --> F["Gercek PAYLOAD<br/>VICTIM"]
    E --> G[Tarayici siteyi 'temiz' raporlar<br/>FALSE NEGATIVE - savunan korlesti]
    F --> H[Tarayici gercek icerigi gordu<br/>cloak delindi - tespit basarili]
    G --> I[Cozum: gercek tarayici + cok-profilli diff]
    I --> F
```
 
---
 
## 9. Test Sonuçları (Kanıt Matrisi)
 
Satırlar savunan tarafın (tarayıcının) yeteneğini, sütunlar saldırganın (cloaker'ın) sofistikasyonunu gösterir. `VICTIM` = cloak delindi (savunan başarılı); `ANALYST` = kanıldı (False Negative).
 
| Tarayıcı (savunan) | Zayıf cloaker (3001) | Güçlü cloaker (3000) |
|---|:---:|:---:|
| `naive_request.py` | ANALYST — kanar (FN, score 5) | ANALYST — kanar (FN, score 5) |
| **`header_spoofed.py`** | **VICTIM — cloak delinir** | **ANALYST — kanar (FN)** |
| `stealth_client.py` | VICTIM — delinir | VICTIM — delinir |
| *(karşılaştırma: gerçek kullanıcı)* | VICTIM (saldırıya uğrar) | VICTIM (saldırıya uğrar) |
 
**Yorum:** `header_spoofed` satırı anahtar: **basit bir UA taklidi zayıf bir cloaker'ı deler, ama güçlü bir cloaker karşısında körleşir** (False Negative). Yalnızca gerçek tarayıcı süren `stealth_client` her iki cloaker'ı da deler. Bu, savunan taraf için merkezi dersi verir: **cloaking'e karşı korunmak HTTP katmanında değil, gerçek tarayıcı + davranış katmanında mümkündür.** Mutlak bir çözüm yoktur; amaç saldırganın gizli kalmasını **imkânsız değil, pahalı** kılmaktır (gerçek tarayıcı sürme maliyeti + çok-profilli diff).

**Eşik (threshold) sınır notu.** `header_spoofed`, güçlü cloaker'da tam **skor 3 = eşik** ile (window.chrome yok +1, eklenti yok +1, dil boş +1) yakalanır; yani sınırın tam üstünde. Eşik `rules.json`'dan ayarlanabilir ve saldırganın elindeki bir kalibrasyondur: eşik 4'e çıkarılsaydı `header_spoofed` cloak'ı **delerdi** (saldırganın False Negative'i artar — daha çok tarayıcı gerçek içeriği görür); 2'ye indirilseydi eksik eklentili meşru kullanıcılar da **yanlışlıkla** kurban yerine analist sanılırdı (saldırganın False Positive'i artar — gerçek hedeflere decoy gider, saldırı etkisizleşir). Eşik seçimi, saldırganın "gizlilik ↔ isabet" dengesini yönetir.
 
`naive_request.py` çıktısında tetiklenen sinyaller: `UA crawler imzası (+3)`, `eklenti yok (+1)`, `navigator.languages boş (+1)` → toplam 5. Tarayıcılar aldıkları sayfayı HTML olarak da kaydeder; bu dosyalar açıldığında aynı URL'nin tarayıcıya ve gerçek kullanıcıya **iki farklı yüz** gösterdiği görsel olarak kanıtlanır.
 
---
 
## 10. Savunma ve İyileştirme ("Nasıl Korunulur / Yönetilir")
 
**Tespit (blue-team).** Cloaking'in zayıf noktası, aynı URL'nin farklı ziyaretçilere farklı içerik döndürmesidir. Savunan taraf sayfayı **birden çok profille** ziyaret edip yanıtları karşılaştırır (diff); içerik farklıysa cloaking yüksek güvenle yakalanır. Bu, saldırganın hangi sinyali taklit ettiğinden bağımsızdır.
 
**MITRE referansları.**
- **DET0898 – Detection of Spoofed User-Agent** (AN2029/AN2031/AN2032): GUI bağlamı olmayan bir sürecin tarayıcı taklidi yapan UA ile HTTP trafiği üretmesini yakalar.
- **M1047 – Audit:** Tarayıcının fingerprint yüzeyini sınırla (örn. font listesini standartla) ki tarayıcı daha az benzersiz olsun.

**Sistem seviyesi önlemler (savunan altyapısı).**
- **TLS/JA3 fingerprinting:** Savunan tarayıcı yalnızca HTTP + JS katmanına bakarsa JavaScript çalıştırmayan cloaker'ları tam ölçemez; ağ seviyesinde JA3 imzası, taklidin tutarsız kaldığı noktaları yakalar. *(Gelecek çalışma.)*
- Çok-profilli / rezidansiyel-IP tarama; davranışsal analiz (fare, zamanlama); bot yönetimi / WAF + tehdit istihbaratı.

**Secure coding dersi (savunan için).** Bir güvenlik tarayıcısı, incelediği sunucunun **tek bir ziyaretteki yanıtına** tek başına güvenmemelidir; sunucu yanıtı daima *untrusted* kabul edilmeli, karar birden çok profilin karşılaştırmasıyla verilmelidir. "Tarayıcı temiz gördü" ≠ "site güvenli".

**Terminoloji notu.** Bu teknik **Defense Evasion** (savunma atlatma) sınıfındadır; saldırganın amacı sisteme girmek değil, güvenlik araçlarından **gizli kalmaktır**. Bu nedenle *RCE* (Remote Code Execution) ve *Lateral Movement* gibi sömürü/yayılma terimleri bu senaryonun merkezinde değildir — cloaking tipik olarak bir saldırı zincirinin **ilk aşamasında** (teslimat/keşif) yer alır; asıl RCE veya yanal hareket, decoy'u aşıp payload'a ulaşan gerçek kurbanda *sonraki* aşamalarda gerçekleşir. Projenin ölçtüğü asıl hata türleri **False Negative** (tarayıcının siteyi yanlışlıkla "temiz" raporlaması — cloaking'in hedefi) ve **False Positive** (meşru kullanıcının yanlışlıkla tarayıcı sanılması — saldırganın isabetini düşürür) ikilisidir; eşik kalibrasyonu (§9) doğrudan bu dengeyi yönetir.
 
---
 
## 11. Neden Önemli (Güncel Tehdit Durumu)
 
Fingerprint tabanlı cloaking, günümüz phishing ekosisteminin standart savunma-atlatma katmanıdır. 2025 tarihli bir çalışmada incelenen phishing sayfalarının büyük çoğunluğunda temel fingerprinting bulunmuştur. Dahası, bu yetenek artık bir hizmet olarak satılmaktadır: 2026'da raporlanan **Blacksite** AiTM phishing kiti, **Cloaked.gg** cloaking servisiyle birlikte pazarlanmakta; güvenlik tarayıcılarına decoy, gerçek hedeflere canlı phishing sayfası sunmaktadır. Bu nedenle otomatik tarayıcıların "temiz URL" sonucu, güvenli değil **sonuçsuz** kabul edilmelidir — tam da bu projenin savunma tezinin dayandığı nokta.
 
---
 
## 12. Sonuç
 
Bu çalışma, T1036.012 tekniğinin tarayıcı parmak izi ile web ortamında saldırgan bir sunucu tarafından nasıl uygulandığını ve bir güvenlik tarayıcısının (savunan tarafın) bu cloaking'den **nasıl korunabileceğini** uçtan uca göstermiştir. Temel bulgu: **cloaking'e karşı savunma, HTTP katmanında değil, gerçek tarayıcı çalıştırma ve çok-profilli karşılaştırma katmanında güçlenir.** Naif ve yalnızca-UA taklidi yapan tarayıcılar güçlü bir cloaker karşısında körleşirken (False Negative), gerçek tarayıcı süren sertleştirilmiş tarayıcı cloak'ı deler. Savunmanın amacı saldırganın gizli kalmasını imkânsız değil, **pahalı** kılmaktır.
 
---
 
## 13. Kaynakça
 
1. MITRE ATT&CK, *Masquerading: Browser Fingerprint (T1036.012)*, v19.1.
2. MITRE ATT&CK, *Virtualization/Sandbox Evasion: System Checks (T1497.001)*; *DET0898*; *M1047 Audit*.
3. MITRE CAPEC-472, *Browser Fingerprinting*.
4. Invernizzi et al., "Cloak of Visibility: Detecting When Machines Browse a Different Web", IEEE S&P, 2016.
5. "Characterizing Phishing Pages by JavaScript Capabilities", arXiv:2509.13186, 2025.
6. Abnormal Security, "Blacksite: New AiTM Phishing Kit Evades URL Scanners via Cloaked.gg", 2026.
---
 
## Ek: Dizin Yapısı
 
```
Browser-Fingerprint/
├── server_defense/          # SALDIRGAN: cloaking sunucuları
│   ├── app.py              # güçlü cloaker (Flask, SOLID, 3000)
│   ├── open_server.py      # zayıf cloaker (sadece UA, 3001)
│   ├── fingerprint.js      # cloaker'ın parmak izi toplayıcısı (JS, zorunlu)
│   └── rules.json          # tespit kuralı kayıt defteri (app.py okur, Open/Closed)
├── scanner/                 # SAVUNAN: güvenlik tarayıcıları
│   ├── naive_request.py    # naif tarama — kolay kanar (FN)
│   ├── header_spoofed.py   # UA taklidi — zayıf cloaker'ı deler, güçlüde kanar
│   └── stealth_client.py   # gerçek tarayıcı — güçlü cloaker'ı bile deler
├── docs/
│   ├── mitre_analysis.md   # MITRE teknik analizi
│   └── detection_report.md # tespit/savunma raporu
├── requirements.txt        # bağımlılıklar (flask, requests, playwright)
├── .gitignore
└── README.md               # ana proje raporu (bu dosya)
```
