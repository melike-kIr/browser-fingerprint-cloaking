# Tespit ve Savunma Raporu
## Fingerprint Tabanlı Cloaking'den Bir Güvenlik Tarayıcısı Nasıl Korunur?
 
> Bu rapor slayttaki "önce güvensiz uygulama → saldırı/atlatma senaryosu → sonra güvenli
> uygulama" akışını **savunan taraf (güvenlik tarayıcısı)** üzerinden izler. Saldırgan,
> cloaking yapan sunucudur. MITRE teknik detayı için `mitre_analysis.md`'ye bakınız.
 
---
 
## 1. Sistem Mimarisi ve Roller
 
```
[Ziyaretçi tarayıcısı]
    └─ fingerprint.js (JS)  →  sinyalleri toplar
            │  POST /evaluate
            ▼
[CLOAKING SUNUCUSU — SALDIRGAN]  →  karar: ANALYST mı VICTIM mi?
            ├─ ANALYST (tarayıcı sanılan) → decoy (zararsız)   ← Masquerading
            └─ VICTIM  (kurban sanılan)   → payload (gerçek içerik)
 
İki cloaker sürümü (saldırgan sofistikasyonu):
  open_server.py (3001)  = ZAYIF cloaker (sadece User-Agent kontrolü)
  app.py         (3000)  = GÜÇLÜ cloaker (tam parmak izi kontrolü, SOLID)
 
[scanner/ — güvenlik tarayıcıları, SAVUNAN]  naive_request · header_spoofed · stealth_client
```

| Taraf | Kim | Amaç |
|---|---|---|
| **Saldırgan** | Cloaking sunucusu | Güvenlik tarayıcısını ayıklayıp decoy göstererek **gizli kalmak** |
| **Savunan** | Güvenlik tarayıcısı | Cloak'ı **delip** gerçek içeriği görmek ve siteyi doğru etiketlemek |

**Verdict anlamı (savunan gözüyle):** `ANALYST` = cloaker tarayıcıyı yakaladı, decoy gösterdi → tarayıcı siteyi yanlışlıkla "temiz" sanır = **False Negative**. `VICTIM` = cloaker tarayıcıyı gerçek kullanıcı sandı, payload'u gösterdi → cloak delindi = **tespit başarısı**.
 
---
 
## 2. Saldırgan Taraf — Cloaking Sunucusu (Zayıf vs Güçlü)
 
Zayıf cloaker (`open_server.py`) ziyaretçiyi **yalnızca User-Agent başlığına** bakarak ayıklar; istemci-tarafı parmak izine (webdriver, WebGL, eklenti, dil) hiç bakmaz:
 
```python
def weak_check(user_agent):
    ua = (user_agent or "").lower()
    if any(k in ua for k in BOT_KEYWORDS):   # sadece kelime araması
        return "ANALYST", "..."
    return "VICTIM", "User-Agent temiz (parmak izi KONTROL EDİLMEDİ)"
```
 
Bu zayıf cloaking, gerçekçi bir User-Agent gönderen herhangi bir tarayıcı tarafından delinebilir. Güçlü cloaker (`app.py`) ise kararı çok sayıda parmak izi sinyaline dayandırır (SOLID; her sinyal ayrı bir kural sınıfı, kurallar `rules.json`'dan yüklenir) ve bu yüzden delinmesi çok daha pahalıdır. İki sürüm, savunan tarafın karşısına **iki farklı zorluk seviyesinde rakip** koyar.
 
---
 
## 3. Savunan Aşama 1 — Güvensiz Durum: Naif Tarayıcı (`naive_request.py`)
 
**Zafiyet:** Naif tarayıcı siteye düz bir HTTP GET atar ve dönen yanıta **olduğu gibi güvenir**. JavaScript çalıştıramaz, parmak izi üretemez; User-Agent'ı `python-requests/...` der.

**Sonuç:** Her iki cloaker da onu anında `ANALYST` damgalar ve yalnızca **decoy** gösterir. Tarayıcı siteyi "temiz" raporlar → **False Negative**. Gerçek kurban ise aynı anda payload'u alır.

**Kök neden:** Savunan taraf, potansiyel cloaking yapan bir sunucunun **tek ziyaretteki yanıtına** güvenmiştir — "gördüğüm sayfa gerçek sayfadır" varsayımı. Cloaking tam da bu güveni sömürür.
 
---
 
## 4. Atlatma Senaryosu — Saldırgan Nasıl "Gizli" Kalır
 
Savunan taraf, artan yetenekte üç tarayıcı sürümüyle cloak'ı delmeye çalışır. Amaç `VICTIM` damgası alıp sunucunun gerçek yüzünü (payload) görmektir.
 
| Tarayıcı (savunan) | Yöntem | JS çalıştırır? |
|---|---|:---:|
| `naive_request.py` | Düz HTTP (requests) | ❌ |
| `header_spoofed.py` | Sahte Chrome User-Agent | ❌ |
| `stealth_client.py` | Gerçek Chromium + tutarlı fingerprint | ✅ |
 
**Kritik gözlem:** `header_spoofed`, User-Agent'ını `Chrome/120` yaparak **zayıf cloaker'ın** tek kontrolünü geçer ve cloak'ı deler. Ama **güçlü cloaker** karşısında JS sinyalleri eksik kaldığından yine `ANALYST` yiyip körleşir (saldırgan gizli kalmayı başarır). Yani basit bir UA taklidi zayıf bir rakibi deler, güçlü bir rakibi delemez.
 
---
 
## 5. Savunan Aşama 2 — Güvenli Durum: Sertleştirilmiş Tarayıcı + Çok-Profilli Tespit
 
**İyileştirme (savunan için "secure coding"), iki katman:**

1. **Gerçek tarayıcıyla görüntüleme (`stealth_client.py`):** JS'i gerçek Chromium'da çalıştırıp fingerprint'i tutarlı sunar (`navigator.webdriver=false`, gerçekçi `languages`/`plugins`, `window.chrome`, tutarlı `permissions.query`, gerçek GPU adıyla WebGL). Böylece güçlü cloaker'ı bile deler ve payload'u görür.
2. **Çok-profilli karşılaştırma (diff) — asıl koruyucu ilke:** Site iki profille (kaba bot + insanlaştırılmış gerçek tarayıcı) ziyaret edilip yanıtlar karşılaştırılır. İçerik **farklıysa** cloaking yüksek güvenle tespit edilir; çünkü dürüst bir site aynı URL'yi herkese aynı gösterir. Bu yöntem, saldırganın hangi sinyali taklit ettiğinden bağımsız çalışır.
 
---
 
## 6. Test Sonuçları (Kanıt Matrisi)
 
Satır = savunan yeteneği, sütun = saldırgan sofistikasyonu. `VICTIM` = cloak delindi (başarı); `ANALYST` = kanıldı (False Negative).
 
| Tarayıcı (savunan) | Zayıf cloaker (3001) | Güçlü cloaker (3000) |
|---|:---:|:---:|
| `naive_request` | ANALYST — kanar (FN) | ANALYST — kanar (FN) |
| **`header_spoofed`** | **VICTIM — cloak delinir** | **ANALYST — kanar (FN)** |
| `stealth_client` | VICTIM — delinir | VICTIM — delinir |
 
**Yorum:** `header_spoofed` satırı anahtar: basit UA taklidi zayıf cloaker'ı deler, güçlü cloaker karşısında körleşir (FN). Yalnızca gerçek tarayıcı süren `stealth_client` her iki rakibi de deler. Ders: **cloaking'e karşı korunmak HTTP katmanında değil, gerçek tarayıcı + davranış katmanında mümkündür.** Mutlak çözüm yoktur; amaç saldırganın gizli kalmasını **imkânsız değil, pahalı** kılmaktır.

**Eşik sınır notu:** `header_spoofed` güçlü cloaker'da tam **skor 3 = eşik** ile yakalanır (sınırın tam üstünde). Eşik `rules.json`'dan ayarlanabilen ve **saldırganın elindeki** bir kalibrasyondur: 4'e çıkarsa `header_spoofed` cloak'ı deler (saldırganın **False Negative**'i ↑ — daha çok tarayıcı gerçek içeriği görür); 2'ye inerse eksik eklentili meşru kullanıcılar da kurban yerine analist sanılır (saldırganın **False Positive**'i ↑ — gerçek hedefe decoy gider, saldırı etkisizleşir).
 
---
 
## 7. Tespit Stratejisi (Blue-Team)
 
**Temel yöntem — çok-profilli karşılaştırma:** Cloaking'in zayıf noktası, aynı URL'nin farklı ziyaretçilere farklı içerik döndürmesidir. Savunan taraf sayfayı birden çok profille (kaba headless + insanlaştırılmış) ziyaret edip yanıtları karşılaştırır; içerik farklıysa cloaking yüksek güvenle tespit edilir.
 
**MITRE tespit referansı:**
- **DET0898 – Detection of Spoofed User-Agent** (analitikler AN2029/AN2031/AN2032): GUI bağlamı olmayan bir sürecin (ör. `powershell.exe`), tarayıcı taklidi yapan bir User-Agent ile HTTP trafiği üretmesini yakalar. User-Agent'ın kurumsal temel çizgiden (baseline) sapması bir göstergedir.
 
---
 
## 8. İyileştirme ve Sistem Seviyesi Önlemler
 
| Önlem | Açıklama |
|---|---|
| **Çok-profilli tarama** | Güvenlik tarayıcılarının rezidansiyel IP ve gerçekçi parmak izleriyle gezip yanıtları karşılaştırması; cloaking'i hangi sinyal taklit edilirse edilsin boşa çıkarır. |
| **TLS / JA3 fingerprinting** | Savunan yalnızca HTTP + JS katmanına bakarsa JS çalıştırmayan cloaker'ları tam ölçemez; ağ seviyesinde JA3 imzası, taklidin tutarsız kaldığı noktaları yakalar. *(Gelecek çalışma.)* |
| **Davranışsal analiz** | Fare hareketi, tıklama zamanlaması, scroll gibi insan davranışlarının üretilmesi/kontrolü. |
| **M1047 – Audit** | Tarayıcının fingerprint yüzeyini sınırla (örn. font listesini standartla) ki tarayıcı daha az benzersiz olsun. |
 
**Secure coding dersi (savunan için):** Bir güvenlik tarayıcısı, incelediği sunucunun **tek ziyaretteki yanıtına** tek başına güvenmemelidir; yanıt daima *untrusted* kabul edilmeli, karar birden çok profilin karşılaştırmasıyla verilmelidir. "Tarayıcı temiz gördü" ≠ "site güvenli".

**Terminoloji:** Teknik **Defense Evasion** sınıfındadır; saldırganın amacı sömürü değil **gizli kalmaktır**. Bu yüzden *RCE* ve *Lateral Movement* bu senaryonun merkezinde değildir (cloaking saldırı zincirinin teslimat/keşif aşamasındadır; RCE/yanal hareket, decoy aşılıp payload'a ulaşan gerçek kurbanda *sonra* gelir). Ölçülen asıl hata türleri **False Negative** ve **False Positive**'dir.
 
---
 
## 9. Sonuç
 
Proje, T1036.012 tekniğinin sunucu taraflı cloaking biçiminde nasıl uygulandığını ve bir güvenlik tarayıcısının bu cloaking'den **nasıl korunabileceğini** uçtan uca göstermiştir. Temel bulgu: **cloaking'e karşı savunma, HTTP katmanında değil, gerçek tarayıcı çalıştırma ve çok-profilli karşılaştırma katmanında güçlenir.** Tespit için DET0898, azaltma için M1047 referans alınmalı; ileri savunma için TLS/JA3 ve davranışsal analiz katmanları eklenebilir.
