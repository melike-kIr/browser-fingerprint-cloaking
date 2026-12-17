"""
app.py  -  FINGERPRINT TABANLI CLOAKING (GÜVENLİ / son düzeltilmiş sürüm) - PYTHON/FLASK
---------------------------------------------------------------------------------------

Zayif surum (open_server.py) yalnizca User-Agent'a bakarken, bu surum TAM parmak izi kontrolu yapar (SOLID).

MITRE ATT&CK eşleştirmesi:
  - T1036.012    Masquerading: Browser Fingerprint  (parmak izine gore maskeleme)
  - T1497.001    Sandbox Evasion: System Checks      (analist/sandbox tespiti)

MANTIK:
  1. Ziyaretçi sayfayı açar, fingerprint.js parmak izini toplar (JS - zorunlu).
  2. İstemci, parmak izini /evaluate'e POST eder.
  3. Sunucu bir "analist skoru" hesaplar.
  4. Skor yüksekse (analist/sandbox/bot)  -> ZARARSIZ decoy döner.
     Skor düşükse (gerçek kurban)         -> payload YER TUTUCU döner.

  Karar SUNUCU tarafında verildiği için, istemci "view-source" ile iki içerik
  varyantını birden göremez -> stealth'in bir parçası budur.

NOT: Payload tarafı bilinçli olarak ZARARSIZ bir yer tutucudur.

"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
import os
import json
from flask import Flask, request, jsonify, Response, send_from_directory


# =====================================================================
# 1. VERİ MODELLERİ (DTO / Value Objects)
# =====================================================================
@dataclass
class VisitorContext:
    """İstemciden gelen parmak izi ve HTTP başlık verilerini kapsüller."""
    fingerprint: Dict[str, Any]
    user_agent: str


@dataclass
class EvaluationResult:
    """Değerlendirme sonucunu tutan veri modeli."""
    score: int
    verdict: str
    signals: List[str] = field(default_factory=list)
    html: str = ""


# =====================================================================
# 2. SOYUT ARAYÜZLER (Interface Segregation & Dependency Inversion)
# =====================================================================
class DetectionRule(ABC):
    """Tüm parmak izi tespit kuralları için ortak sözleşme (Open/Closed)."""

    @abstractmethod
    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        """
        Kural tetiklenirse (puan, açıklama) döner; tetiklenmezse None döner.
        """
        pass


class ContentProvider(ABC):
    """Karara göre gösterilecek sayfa varyantlarını sağlayan arayüz."""

    @abstractmethod
    def get_content(self, verdict: str) -> str:
        pass


class AuditLogger(ABC):
    """Ziyaret kayıtlarını tutan loglama arayüzü."""

    @abstractmethod
    def log(self, context: VisitorContext, result: EvaluationResult) -> None:
        pass


# =====================================================================
# 3. SOMUT KURAL SINIFLARI (Single Responsibility & Liskov Substitution)
# =====================================================================
class WebdriverRule(DetectionRule):
    RULE_ID = "webdriver"

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        if context.fingerprint.get("webdriver"):
            return 3, "navigator.webdriver=true (+3)"
        return None


class UserAgentBotRule(DetectionRule):
    RULE_ID = "ua_bot"
    CRAWLERS = ("bot", "crawl", "spider", "slurp", "python-requests", "curl", "wget", "go-http")

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        ua = context.user_agent.lower()
        if "headless" in ua:
            return 3, "UA headless (+3)"
        if any(k in ua for k in self.CRAWLERS):
            return 3, "UA crawler imzası (+3)"
        return None


class WebGLRenderRule(DetectionRule):
    RULE_ID = "webgl_render"
    VM_RENDERERS = ("swiftshader", "llvmpipe", "mesa", "virtualbox", "vmware")

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        renderer = (context.fingerprint.get("webglRenderer") or "").lower()
        if any(k in renderer for k in self.VM_RENDERERS):
            return 2, "WebGL yazılımsal/VM render (+2)"
        return None


class PermissionMismatchRule(DetectionRule):
    RULE_ID = "permission_mismatch"

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        if context.fingerprint.get("permissionMismatch"):
            return 2, "permission tutarsızlığı (+2)"
        return None


class ChromeObjectRule(DetectionRule):
    RULE_ID = "chrome_object"

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        ua = context.user_agent.lower()
        if not context.fingerprint.get("hasChromeObject") and "chrome" in ua:
            return 1, "window.chrome eksik (+1)"
        return None


class EnvironmentAnomalyRule(DetectionRule):
    RULE_ID = "environment_anomaly"

    def evaluate(self, context: VisitorContext) -> Optional[Tuple[int, str]]:
        fp = context.fingerprint
        score = 0
        notes = []

        if fp.get("pluginCount", 0) == 0:
            score += 1
            notes.append("eklenti yok (+1)")

        if not fp.get("languages"):
            score += 1
            notes.append("navigator.languages boş (+1)")

        hc = fp.get("hardwareConcurrency", None)
        if hc is not None and hc <= 1:  # 0 veya 1 cekirdek -> supheli/sandbox
            score += 1
            notes.append("hardwareConcurrency<=1 (+1)")

        scr = fp.get("screen") or {}
        if scr.get("w") == 0 or scr.get("h") == 0:
            score += 2
            notes.append("ekran 0px (+2)")

        if score > 0:
            return score, ", ".join(notes)
        return None


# =====================================================================
# 4. SERVİS VE ALTYAPI SINIFLARI
# =====================================================================
class LabContentProvider(ContentProvider):
    """Masquerading (T1036) için zararsız decoy ve lab yer tutucu şablonları."""

    BENIGN_HTML = """
      <div style="border:2px solid #2a7;padding:20px;border-radius:8px;background:#eafaf1">
        <h2>📄 Kurumsal Duyurular</h2>
        <p>Değerli ziyaretçimiz, hizmetlerimizle ilgili güncel duyurular için
           bültenimize abone olabilirsiniz. İyi günler dileriz.</p>
        <small>[LAB] Bu, analiste/bota gösterilen ZARARSIZ decoy sayfadır.</small>
      </div>"""

    PAYLOAD_PLACEHOLDER_HTML = """
      <div style="border:2px solid #c33;padding:20px;border-radius:8px;background:#fdecea">
        <h2>⚠️ [LAB] PAYLOAD YER TUTUCU</h2>
        <p>Gerçek bir saldırıda, bu noktada "kurban"a özel içerik sunulurdu.</p>
        <p><b>Bu laboratuvar zararlı bir içerik TAŞIMAZ.</b></p>
      </div>"""

    def get_content(self, verdict: str) -> str:
        return self.BENIGN_HTML if verdict == "ANALYST" else self.PAYLOAD_PLACEHOLDER_HTML


class ConsoleAuditLogger(AuditLogger):
    def log(self, context: VisitorContext, result: EvaluationResult) -> None:
        timestamp = datetime.now(timezone.utc).isoformat()
        print(f'[{timestamp}] verdict={result.verdict} score={result.score} ua="{context.user_agent}"')


class CloakingService:
    """Kuralları çalıştırıp nihai maskeleme kararını veren orkestratör."""

    def __init__(
        self,
        rules: List[DetectionRule],
        content_provider: ContentProvider,
        logger: AuditLogger,
        threshold: int = 3
    ):
        self.rules = rules
        self.content_provider = content_provider
        self.logger = logger
        self.threshold = threshold

    def process_visitor(self, context: VisitorContext) -> EvaluationResult:
        total_score = 0
        triggered_signals = []

        for rule in self.rules:
            outcome = rule.evaluate(context)
            if outcome:
                points, description = outcome
                total_score += points
                triggered_signals.append(description)

        verdict = "ANALYST" if total_score >= self.threshold else "VICTIM"
        html_content = self.content_provider.get_content(verdict)

        result = EvaluationResult(
            score=total_score,
            verdict=verdict,
            signals=triggered_signals,
            html=html_content
        )
        self.logger.log(context, result)
        return result


# =====================================================================
# 5. WEB SUNUCUSU VE BAĞIMLILIK ENJEKSİYONU (Flask Katmanı)
# =====================================================================
LOADER_HTML = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>Yükleniyor...</title>
<style>body{font-family:system-ui;max-width:720px;margin:40px auto;padding:0 16px}
pre{background:#111;color:#0f0;padding:12px;border-radius:6px;overflow:auto;font-size:12px}</style>
</head><body>
<h1>Fingerprint Cloaking Lab</h1>
<div id="content"><p>İçerik yükleniyor...</p></div>
<hr>
<h3>🔎 Karar paneli</h3>
<pre id="debug">...</pre>
<script src="/public/fingerprint.js"></script>
<script>
(async () => {
  const content = document.getElementById('content');
  const dbg = document.getElementById('debug');
  let done = false;
  const fail = (m) => {
    content.innerHTML = '<p style="color:#c33"><b>Hata:</b> ' + m + '</p>';
    dbg.textContent = 'HATA: ' + m;
  };
  // Zaman asimi bekcisi: 5 sn icinde bitmezse sessizce takilma, hatayi yaz.
  setTimeout(() => {
    if (!done) fail('Zaman asimi (5sn): collectFingerprint takildi ya da /evaluate yanit vermedi. F12 -> Console ac, kirmizi satiri gonder.');
  }, 5000);
  try {
    if (typeof collectFingerprint !== 'function') {
      throw new Error('fingerprint.js yuklenemedi -> public/fingerprint.js dogru yerde mi? (404)');
    }
    const fp = await collectFingerprint();
    const res = await fetch('/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(fp)
    });
    if (!res.ok) throw new Error('/evaluate HTTP ' + res.status);
    const data = await res.json();
    done = true;
    content.innerHTML = data.html;
    dbg.textContent =
      JSON.stringify({ verdict: data.verdict, score: data.score, signals: data.signals }, null, 2);
  } catch (e) {
    done = true;
    fail(e.message + '\\n\\n' + (e.stack || ''));
  }
})();
</script>
</body></html>"""


def create_app() -> Flask:
    app = Flask(__name__)
    here = os.path.dirname(os.path.abspath(__file__))

    # --- Kural kayıt defteri (Open/Closed) ---
    # Yeni sinyal eklemek için: (1) DetectionRule alt sınıfı yaz, (2) RULE_ID ver,
    # (3) rules.json'a ekle. create_app değişmeden yeni kural devreye girer.
    registry = {
        cls.RULE_ID: cls for cls in (
            WebdriverRule,
            UserAgentBotRule,
            WebGLRenderRule,
            PermissionMismatchRule,
            ChromeObjectRule,
            EnvironmentAnomalyRule,
        )
    }

    # Etkin kural listesi ve eşik rules.json'dan okunur.
    # Dosya yoksa/bozuksa: tüm kurallara ve varsayılan eşiğe güvenli şekilde dönülür.
    threshold = 3
    enabled_ids = list(registry.keys())
    try:
        with open(os.path.join(here, "rules.json"), "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
        threshold = int(cfg.get("threshold", threshold))
        ids = [r["id"] for r in cfg.get("enabled_rules", []) if r.get("id") in registry]
        if ids:
            enabled_ids = ids
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        pass  # güvenli fallback: kodda tanımlı tüm kurallar + varsayılan eşik

    rules: List[DetectionRule] = [registry[rule_id]() for rule_id in enabled_ids]
    cloaking_service = CloakingService(
        rules=rules,
        content_provider=LabContentProvider(),
        logger=ConsoleAuditLogger(),
        threshold=threshold,
    )

    @app.route("/")
    def index():
        return Response(LOADER_HTML, mimetype="text/html")

    @app.route("/public/fingerprint.js")
    def fingerprint_js():
        return send_from_directory(
            here,                                    
            "fingerprint.js",                         
            mimetype="application/javascript"
        )

    @app.route("/evaluate", methods=["POST"])
    def evaluate():
        fp = request.get_json(silent=True) or {}
        ua = request.headers.get("User-Agent", "")
        context = VisitorContext(fingerprint=fp, user_agent=ua)
        result = cloaking_service.process_visitor(context)

        return jsonify({
            "score": result.score,
            "verdict": result.verdict,
            "signals": result.signals,
            "html": result.html
        })

    return app


if __name__ == "__main__":
    PORT = 3000
    application = create_app()
    print(f"\nLAB sunucusu çalışıyor: http://127.0.0.1:{PORT}")
    application.run(host="127.0.0.1", port=PORT, debug=False)