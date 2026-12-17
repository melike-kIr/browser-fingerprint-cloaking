"""
naive_request.py  -  NAİF TARAYICI (savunan taraf — en kaba seviye)

Bu istemci, bir güvenlik tarayıcısının (Google Safe Browsing, urlscan.io, VirusTotal
gibi) en kaba halini temsil eder: düz bir HTTP isteği. Hiçbir kılık yok.

- JavaScript ÇALIŞTIRAMAZ -> fingerprint.js'in topladığı sinyalleri üretemez.
- User-Agent'ı "python-requests/..." der -> sunucu bunu anında bot olarak yakalar.

Beklenen sonuç: verdict = ANALYST  ->  yalnızca ZARARSIZ decoy sayfayı görür.
(Yani cloaking başarılı: saldırgan bu "analist"ten gizli kaldı.)

Kurulum:
    pip install requests

Çalıştırma (sunucu ayrı terminalde açıkken):
    python naive_request.py http://127.0.0.1:3000
"""

import sys
import requests

TARGET = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"


def run_naive(target):
    # 1) Ana sayfayı iste (gerçek tarayıcı burada JS çalıştırırdı; biz çalıştıramayız)
    requests.get(target, timeout=10)

    # 2) Değerlendirmeyi iste. JS çalıştıramadığımız için parmak izi BOŞ gider.
    #    User-Agent'ı da requests kendi varsayılanıyla "python-requests/..." gönderir.
    empty_fingerprint = {}
    res = requests.post(f"{target}/evaluate", json=empty_fingerprint, timeout=10)
    return res.json()


if __name__ == "__main__":
    print(f"[*] Hedef: {TARGET}")
    print("[*] Naif istemci: düz HTTP, JavaScript yok, kılık yok.\n")

    data = run_naive(TARGET)

    # Güçlü sunucu (app.py) score+signals döner; zayıf sunucu (open_server.py) reason döner.
    print(f"    verdict : {data.get('verdict')}")
    if "score" in data:
        print(f"    score   : {data.get('score')}")
        print(f"    signals : {data.get('signals')}")
    if "reason" in data:
        print(f"    reason  : {data.get('reason')}")
    print()

    if data.get("verdict") == "ANALYST":
        print(" CLOAK DELİNEMEDİ: Cloaker bizi ANALYST sandı -> yalnızca zararsız decoy gördük.")
        print("   (= False Negative: siteyi yanlışlıkla 'temiz' sanırdık; cloaker gizli kaldı.)")
    else:
        print(" Cloak delindi: gerçek içerik göründü (bu naif tarayıcı için beklenmedik).")