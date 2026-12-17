/*
 * fingerprint.js  -  TARAYICI PARMAK İZİ TOPLAYICI (istemci tarafı)
 * ------------------------------------------------------------------
 * LABORATUVAR AMAÇLIDIR. Yalnızca localhost'ta, kendi makinende çalıştır.
 *
 * Bu script, tarayıcıdan bir dizi "sinyal" toplar. Tek başına bu kod
 * zararlı DEĞİLDİR; aynı teknikler anti-fraud ve analytics sistemlerinde
 * de kullanılır. Zararlı olan, bu sinyallerin "cloaking" (gizlenme) için
 * kullanılmasıdır -> bkz. server.js
 *
 * Topladığımız sinyaller, bir ziyaretçinin GERÇEK bir kullanıcı mı yoksa
 * bir güvenlik analisti / sandbox / headless bot mu olduğunu kestirmeye
 * yarar (MITRE ATT&CK T1497.001 - System Checks).
 */

async function collectFingerprint() {
  const fp = {};

  // --- Temel navigator sinyalleri ---
  fp.userAgent = navigator.userAgent;
  // navigator.webdriver = true -> otomasyon (Selenium/Puppeteer) klasik işareti
  fp.webdriver = navigator.webdriver === true;
  fp.languages = navigator.languages || [];
  fp.platform = navigator.platform;
  fp.hardwareConcurrency = navigator.hardwareConcurrency || 0;
  fp.deviceMemory = navigator.deviceMemory || 0;
  fp.pluginCount = (navigator.plugins && navigator.plugins.length) || 0;
  fp.touchSupport = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;

  // --- Ekran / pencere ---
  fp.screen = { w: screen.width, h: screen.height, dpr: window.devicePixelRatio };

  // --- Zaman dilimi ---
  try {
    fp.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch (e) { fp.timezone = null; }

  // --- window.chrome var mı? (gerçek Chrome'da vardır, bazı headless'larda yoktur) ---
  fp.hasChromeObject = !!window.chrome;

  // --- İzin (Permissions) tutarsızlığı: klasik headless tespiti ---
  // Headless Chrome'da Notification.permission 'denied' iken
  // permissions.query 'prompt'/'default' döndürebilir -> tutarsızlık.
  try {
    const perm = await navigator.permissions.query({ name: 'notifications' });
    fp.permissionMismatch =
      (Notification.permission === 'denied' && perm.state !== 'denied');
  } catch (e) { fp.permissionMismatch = false; }

  // --- WebGL donanım bilgisi: yazılımsal render -> VM/sandbox işareti ---
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    fp.webglVendor = gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL);
    fp.webglRenderer = gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL);
  } catch (e) {
    fp.webglVendor = null;
    fp.webglRenderer = null;
  }

  // --- Canvas parmak izi: aynı donanım/sürücü -> aynı hash ---
  try {
    const c = document.createElement('canvas');
    const ctx = c.getContext('2d');
    ctx.textBaseline = 'top';
    ctx.font = "14px 'Arial'";
    ctx.fillStyle = '#f60';
    ctx.fillRect(10, 10, 100, 30);
    ctx.fillStyle = '#069';
    ctx.fillText('fp-lab-2026', 12, 18);
    fp.canvasHash = simpleHash(c.toDataURL());
  } catch (e) { fp.canvasHash = null; }

  return fp;
}

// Basit, kriptografik olmayan hash (demo için yeterli)
function simpleHash(str) {
  let h = 0;
  for (let i = 0; i < str.length; i++) {
    h = (Math.imul(31, h) + str.charCodeAt(i)) | 0;
  }
  return (h >>> 0).toString(16);
}