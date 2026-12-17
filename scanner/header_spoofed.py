"""
header_spoofed.py  -  UA TAKLİTİ YAPAN TARAYICI (orta seviye, savunan taraf)

Bu tarayıcı, naive_request'ten bir adım gelişmiştir: gerçek bir kullanıcı gibi
görünmek için User-Agent başlığını Chrome'a benzetir. AMAÇ, cloaking yapan sunucunun
onu "gerçek kullanıcı" sanıp GERÇEK içeriği (payload) göstermesini sağlamak — yani
cloak'ı delip sitenin asıl yüzünü ortaya çıkarmak.

ANCAK yine düz HTTP'dir, JavaScript ÇALIŞTIRAMAZ; fingerprint.js'in beklediği
sinyalleri (webdriver, WebGL, eklenti...) üretemez.

Beklenen sonuç (tarayıcı / savunan gözüyle):
  - Zayıf cloaker (open_server.py, 3001) karşısında -> VICTIM: cloak DELİNİR, gerçek içerik görülür
  - Güçlü cloaker (app.py, 3000) karşısında          -> ANALYST: cloak DELİNEMEZ, yalnızca decoy
                                                        görülür (= False Negative)

Yani: basit UA taklidi zayıf bir cloaker'ı deler, ama parmak izine bakan güçlü bir
cloaker'ı delemez -> çünkü JS sinyalleri eksik kalır. Güçlü cloaking'i delmek için
gerçek tarayıcı gerekir (bkz. stealth_client.py).

"""

import os
import sys
import requests

TARGET = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"
OUTPUT_FILE = "header_spoofed_gorunumu.html"

# Gerçek bir Chrome gibi görünen sahte User-Agent (HTTP katmanını kandırır)
FAKE_CHROME_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def run_header_spoof(target):
    headers = {"User-Agent": FAKE_CHROME_UA}
    # JS çalıştıramadığımız için parmak izi boş gider; sadece header taklidi var.
    empty_fingerprint = {}
    res = requests.post(f"{target}/evaluate", json=empty_fingerprint,
                        headers=headers, timeout=10)
    return res.json()


def save_as_page(data):
    page = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>Header-spoof görünümü</title>
<style>body{{font-family:system-ui;max-width:720px;margin:40px auto;padding:0 16px}}</style>
</head><body>
<h1>🎭 UA taklidi yapan tarayıcının (savunan) gördüğü sayfa</h1>
<p><b>verdict:</b> {data.get('verdict')}</p>
<hr>
{data.get('html','')}
</body></html>"""
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(page)
    return os.path.abspath(OUTPUT_FILE)


if __name__ == "__main__":
    print(f"[*] Hedef: {TARGET}")
    print("[*] Header-spoof istemci: UA = sahte Chrome, ama JavaScript YOK.\n")

    data = run_header_spoof(TARGET)

    print(f"    verdict : {data.get('verdict')}")
    if "score" in data:
        print(f"    score   : {data.get('score')}")
        print(f"    signals : {data.get('signals')}")
    if "reason" in data:
        print(f"    reason  : {data.get('reason')}")
    print()

    if data.get("verdict") == "VICTIM":
        print(" CLOAK DELİNDİ: Cloaker bizi gerçek kullanıcı sandı -> gerçek içerik (payload) göründü.")
        print("   (Zayıf cloaker, basit User-Agent taklidiyle delindi.)")
    else:
        print(" CLOAK DELİNEMEDİ: Cloaker bizi ANALYST sandı -> yalnızca decoy gördük = False Negative.")
        print("   (Güçlü cloaker: UA Chrome diyor ama JS sinyalleri eksik -> tutarsızlık yakalandı.)")

    path = save_as_page(data)
    print(f"\n🌐 Bu istemcinin gördüğü sayfa kaydedildi: {path}")
