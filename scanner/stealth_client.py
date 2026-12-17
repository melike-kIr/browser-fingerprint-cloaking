"""
stealth_client.py  -  GERÇEK TARAYICI SÜREN TARAYICI (savunan — en yetkin seviye)

AMAÇ: Cloaking yapan sunucunun (app.py) maskesini düşürmek. Bunun için istemci
kendini GERÇEK bir kurban tarayıcısıymış gibi gösterir; başarılı olursa sunucu
'VICTIM' kararı verir ve gizli payload'u ortaya çıkarır.

NEDEN PLAYWRIGHT? naive_request / header_spoofed JavaScript çalıştıramadığı için
canvas/WebGL/webdriver sinyallerini üretemez ve sunucu bu eksiklikten yakalar.
Stealth istemci GERÇEK bir Chromium sürer -> fingerprint.js gerçekten çalışır ->
üstüne otomasyon izlerini de siler.

"""

import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"

# İnsan gibi, 'Headless' içermeyen gerçekçi bir User-Agent (app.py kontrol 2'yi susturur)
REAL_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# --- Sayfa yüklenmeden ÖNCE enjekte edilen otomasyon-izi silici yamalar ---
# Her blok, app.py'deki belirli bir tespit kuralını hedefler.
STEALTH_PATCHES = """
// [Kontrol 1] navigator.webdriver = true -> otomasyon işareti. false yap.
Object.defineProperty(navigator, 'webdriver', { get: () => false });

// [Kontrol 7] navigator.languages boş -> bot. Gerçekçi dil listesi ver.
Object.defineProperty(navigator, 'languages', { get: () => ['tr-TR', 'tr', 'en-US', 'en'] });

// [Kontrol 6] eklenti yok -> bot. Sahte eklenti listesi uydur.
Object.defineProperty(navigator, 'plugins', {
  get: () => [{ name: 'Chrome PDF Viewer' }, { name: 'Chromium PDF Viewer' }, { name: 'Native Client' }]
});

// [Kontrol 5] window.chrome yok ama UA Chrome diyor -> tutarsızlık. chrome objesi ekle.
window.chrome = { runtime: {} };

// [Kontrol 4] permission tutarsızlığı -> headless. query'yi Notification.permission ile tutarlı döndür.
const _origQuery = navigator.permissions.query.bind(navigator.permissions);
navigator.permissions.query = (params) =>
  (params && params.name === 'notifications')
    ? Promise.resolve({ state: Notification.permission })
    : _origQuery(params);

// [Kontrol 3] WebGL yazılımsal/VM render (SwiftShader/llvmpipe) -> sandbox.
// UNMASKED_VENDOR (37445) ve UNMASKED_RENDERER (37446) için gerçek GPU adı döndür.
const _getParam = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function (p) {
  if (p === 37445) return 'Google Inc. (NVIDIA)';
  if (p === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)';
  return _getParam.call(this, p);
};
"""


def run_stealth(target):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=REAL_UA,
            locale="tr-TR",
            viewport={"width": 1920, "height": 1080},  # [Kontrol 9] ekran 0px olmasın
        )
        # Yamalar, sayfanın kendi scriptlerinden ÖNCE çalışmalı:
        context.add_init_script(STEALTH_PATCHES)

        page = context.new_page()
        page.goto(target, wait_until="networkidle", timeout=20000)

        # fingerprint.js -> /evaluate -> #content doldurulana kadar bekle
        page.wait_for_function(
            "document.querySelector('#debug') && !document.querySelector('#debug').textContent.startsWith('...')",
            timeout=10000,
        )

        content = page.inner_text("#content").strip()
        debug = page.inner_text("#debug").strip()

        browser.close()
        return content, debug


if __name__ == "__main__":
    print(f"[*] Hedef: {TARGET}")
    print("[*] Stealth Chromium sürülüyor (gerçek tarayıcı + iz silme)...\n")
    content, debug = run_stealth(TARGET)

    print("--- Sunucu kararı (debug paneli) ---")
    print(debug)
    print("\n--- Dönen içerik ---")
    print(content)

    if "PAYLOAD" in content.upper():
        print("\n BAŞARILI: Maske düştü, sunucu bizi VICTIM sandı -> gizli payload ortaya çıktı.")
    else:
        print("\n Yakalandık: Sunucu ANALYST dedi -> yalnızca zararsız decoy gördük.")