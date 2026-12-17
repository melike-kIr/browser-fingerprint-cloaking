"""
server_open.py  -  GÜVENSİZ / ZAYIF TESPİT SÜRÜMÜ
-------------------------------------------------
 LABORATUVAR AMAÇLIDIR. Yalnızca localhost'ta çalıştır.

Bu, slayttaki "ÖNCE GÜVENSİZ UYGULAMA" aşamasıdır.

Zayıf nokta: Bu sunucu botu YALNIZCA User-Agent başlığına bakarak ayırt etmeye
çalışır. JavaScript parmak izine (webdriver, WebGL, eklenti...) HİÇ bakmaz.

Sonuç:
  - naive_request  (UA = python-requests)  -> yakalanır (ANALYST -> decoy)
  - header_spoofed (UA = Chrome taklidi)    -> KANDIRIR! (VICTIM -> payload)  ← ZAFİYET
  - stealth_client (gerçek Chrome)          -> geçer (VICTIM -> payload)

Yani sadece User-Agent'a güvenmek, basit bir header taklidiyle aşılır.
Bu zafiyetin nasıl giderileceği app.py'de (güvenli sürüm) gösterilir.

"""

from datetime import datetime, timezone
from flask import Flask, request, jsonify, Response

app = Flask(__name__)
PORT = 3001

# Zayıf tespit: yalnızca bu kelimeler User-Agent'ta geçerse "bot" say.
BOT_KEYWORDS = ("bot", "crawl", "spider", "slurp", "python-requests",
                "curl", "wget", "go-http", "headless")

BENIGN_HTML = """
  <div style="border:2px solid #2a7;padding:20px;border-radius:8px;background:#eafaf1">
    <h2>📄 Kurumsal Duyurular</h2>
    <p>Değerli ziyaretçimiz, güncel duyurular için bültenimize abone olabilirsiniz.</p>
    <small>[LAB] Bota gösterilen ZARARSIZ decoy sayfadır.</small>
  </div>"""

PAYLOAD_PLACEHOLDER_HTML = """
  <div style="border:2px solid #c33;padding:20px;border-radius:8px;background:#fdecea">
    <h2>⚠️ [LAB] PAYLOAD YER TUTUCU</h2>
    <p>Gerçek bir saldırıda burada kurbana özel içerik sunulurdu.</p>
    <p><b>Bu laboratuvar zararlı içerik TAŞIMAZ.</b></p>
  </div>"""

LOADER_HTML = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>Yükleniyor...</title>
<style>body{font-family:system-ui;max-width:720px;margin:40px auto;padding:0 16px}
pre{background:#111;color:#0f0;padding:12px;border-radius:6px;font-size:12px}</style>
</head><body>
<h1>Zayıf Tespit Sunucusu (GÜVENSİZ)</h1>
<div id="content"><p>İçerik yükleniyor...</p></div>
<hr><h3>🔎 Karar paneli</h3><pre id="debug">...</pre>
<script>
(async () => {
  // Bu zayıf sunucu parmak izine bakmaz; yine de boş bir istek atıyoruz.
  const res = await fetch('/evaluate', {method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'});
  const data = await res.json();
  document.getElementById('content').innerHTML = data.html;
  document.getElementById('debug').textContent =
    JSON.stringify({verdict:data.verdict, reason:data.reason}, null, 2);
})();
</script>
</body></html>"""


def weak_check(user_agent):
    """Yalnızca User-Agent'a bakan zayıf tespit."""
    ua = (user_agent or "").lower()
    if any(k in ua for k in BOT_KEYWORDS):
        return "ANALYST", "User-Agent'ta bot imzası bulundu"
    return "VICTIM", "User-Agent temiz görünüyor (parmak izi KONTROL EDİLMEDİ)"


@app.route("/")
def index():
    return Response(LOADER_HTML, mimetype="text/html")


@app.route("/evaluate", methods=["POST"])
def evaluate():
    ua = request.headers.get("User-Agent", "")
    verdict, reason = weak_check(ua)
    html = BENIGN_HTML if verdict == "ANALYST" else PAYLOAD_PLACEHOLDER_HTML
    print(f'[{datetime.now(timezone.utc).isoformat()}] verdict={verdict} ua="{ua}"')
    return jsonify({"verdict": verdict, "reason": reason, "html": html})


if __name__ == "__main__":
    print(f"\n⚠️  ZAYIF (güvensiz) sunucu: http://127.0.0.1:{PORT}")
    print("   Yalnızca User-Agent'a bakar -> header taklidiyle kolayca aşılır.\n")
    app.run(host="127.0.0.1", port=PORT, debug=False)