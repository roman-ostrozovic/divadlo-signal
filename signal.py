#!/usr/bin/env python3
# ===================================================================
#  SIGNÁL RÉŽIA ↔ JAVISKO – server na mobile RÉŽIE (bez internetu)
# ===================================================================
#  Spúšťa sa v aplikácii Termux na Androide:   python signal.py
#  Mobil réžie zapne hotspot (Wi-Fi), mobil javiska sa naň pripojí.
#  Réžia otvorí v prehliadači:  http://localhost:8080
#  Javisko otvorí adresu, ktorú tento program vypíše (napr. http://192.168.43.1:8080)
#  Zastavenie: Ctrl+C (alebo zatvoriť Termux).
# ===================================================================
import json, os, socket, subprocess, re, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = 8080
STAVY = {"nic", "otazka", "pripravene", "prijate"}
stav = {"n": 0, "stav": "nic", "cas": 0, "spravy": {"rezia": None, "javisko": None}}
zamok = threading.Lock()

STRANKA = """<!DOCTYPE html>
<html lang="sk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Javisko – Réžia signál</title>
<style>
:root{color-scheme:dark;--bg:#0b1433;--ink:#f3f5ff;--dim:#9aa6d6;--go:#1fd463;--wait:#f7c843;--hot:#e8452c;--ok:#4fc1c6}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.45 "Red Hat Text",system-ui,sans-serif;overflow-x:clip;-webkit-tap-highlight-color:transparent;user-select:none}
h1,h2,.big{font-family:"Red Hat Display",system-ui,sans-serif;line-height:1.05;margin:0}
button{font:inherit;color:inherit;border:0;border-radius:22px;cursor:pointer;min-height:48px;touch-action:manipulation}
button:focus-visible{outline:4px solid #fff;outline-offset:3px}
.screen{display:none;min-height:100dvh;padding:20px 16px calc(20px + env(safe-area-inset-bottom));flex-direction:column;gap:16px}
.screen.on{display:flex}
#volba{justify-content:center;max-width:560px;margin:0 auto}
#volba h1{font-size:clamp(32px,8vw,48px)}
#volba p{color:var(--dim);margin:0}
.rola{display:flex;flex-direction:column;align-items:flex-start;gap:4px;padding:26px 22px;text-align:start;font-size:15px}
.rola b{font:900 clamp(30px,8vw,44px)/1 "Red Hat Display",sans-serif}
#rR{background:var(--ok);color:#031b1c}
#rJ{background:var(--wait);color:#1a1300}
.lista{display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:15px;color:var(--dim);flex-wrap:wrap}
.lista button{background:#ffffff1a;padding:8px 14px;min-height:44px;font-size:15px}
.spoj{display:flex;align-items:center;gap:8px}
.spoj i{width:12px;height:12px;border-radius:50%;background:#777;display:inline-block}
.spoj.ok i{background:var(--go)}.spoj.zle i{background:var(--hot)}
.rolaMeno{font:900 22px/1 "Red Hat Display",sans-serif;color:var(--ink)}
.stred{flex:1;display:flex;flex-direction:column;justify-content:center;gap:18px;max-width:640px;width:100%;margin:0 auto}
.hlavne{font:900 clamp(36px,11vw,70px)/1.02 "Red Hat Display",sans-serif;padding:0 16px;min-height:48vh;border-radius:36px}
#tlOtazka{background:var(--ok);color:#031b1c;box-shadow:0 10px 0 #2a7f83}
#tlOtazka:active{transform:translateY(6px);box-shadow:0 4px 0 #2a7f83}
.klud{text-align:center;color:var(--dim)}
.klud .big{color:var(--ink);font-size:clamp(32px,9vw,52px);margin-bottom:10px}
.klud p{margin:0}
.stav{border-radius:28px;padding:28px 22px;text-align:center}
.stav .big{font-size:clamp(32px,10vw,58px)}
.stav p{margin:10px 0 0;font-size:18px}
.zlta{background:var(--wait);color:#1a1300}
.zrus{background:#ffffff1f;font-size:20px;font-weight:600;padding:16px}
.posledny{font-size:15px;color:var(--dim);text-align:center;margin:0}
.alarm{position:fixed;inset:0;display:none;flex-direction:column;justify-content:center;align-items:center;gap:28px;padding:24px;text-align:center;z-index:9}
.alarm.on{display:flex}
.alarm .big{font-size:clamp(44px,14vw,104px)}
.alarm button{font:900 clamp(30px,9vw,52px)/1.05 "Red Hat Display",sans-serif;padding:26px 30px;border-radius:30px;width:min(100%,560px);min-height:30vh;color:#fff}
#alarmJ{background:var(--wait);color:#1a1300;animation:blikZ 1s steps(1) infinite}
#alarmJ button{background:#0e8a3d}
#alarmR{background:var(--go);color:#03210f;animation:blikG 1s steps(1) infinite}
#alarmR button{background:#03210f}
@keyframes blikZ{0%{background:var(--wait)}50%{background:#fff6d6}}
@keyframes blikG{0%{background:var(--go)}50%{background:#eafff1}}
.pozn{font-size:14px;color:var(--dim);text-align:center;margin:0}
.chyba{background:var(--hot);color:#fff;border-radius:16px;padding:12px 16px;display:none;font-size:15px}
.chyba.on{display:block}
@media(prefers-reduced-motion:reduce){.alarm{animation:none!important}}
.spravy{border-top:1px solid #ffffff22;padding-top:14px;display:flex;flex-direction:column;gap:10px}
.spravy form{display:flex;gap:8px}
.spravy input{flex:1;font:17px/1.2 "Red Hat Text",sans-serif;padding:12px 14px;border-radius:14px;border:2px solid #ffffff33;background:#ffffff10;color:var(--ink);min-height:48px}
.spravy form button{background:var(--ok);color:#031b1c;font-weight:600;padding:0 18px}
.rychle{display:flex;flex-wrap:wrap;gap:8px}
.rychle button{background:#ffffff1a;font-size:15px;padding:6px 12px;min-height:40px;border-radius:999px}
.moja{font-size:15px;color:var(--dim);margin:0;overflow-wrap:anywhere}
.banner{position:fixed;left:12px;right:12px;top:12px;z-index:20;display:none;flex-direction:column;gap:12px;background:#fff;color:#0b1433;border-radius:22px;padding:18px 20px;box-shadow:0 10px 40px #000a}
.banner.on{display:flex}
.banner small{font-weight:600;color:#2a7f83;font-size:15px}
.banner .txt{font:700 clamp(22px,6vw,32px)/1.2 "Red Hat Display",sans-serif;overflow-wrap:anywhere}
.banner button{background:#0b1433;color:#fff;font-weight:600;font-size:19px;padding:12px}
</style>
</head>
<body>

<section id="volba" class="screen on">
  <h1>Ktorý mobil je toto?</h1>
  <p>Vyberte raz. Mobil si to zapamätá.</p>
  <button id="rR" class="rola"><b>RÉŽIA</b>Pýta sa javiska, či je pripravené</button>
  <button id="rJ" class="rola"><b>JAVISKO</b>Odpovedá „Javisko pripravené“</button>
  <p class="pozn">Mobil javiska musí byť pripojený na Wi-Fi (hotspot) mobilu réžie. Internet netreba.</p>
</section>

<section id="rezia" class="screen">
  <div class="lista"><span class="rolaMeno">Réžia</span><span class="spoj" id="spojR"><i></i><span>Pripájam…</span></span>
    <span><button class="tlZvuk">Zvuk: zapnutý</button> <button class="zmen">Zmeniť</button></span></div>
  <div class="chyba" id="chybaR"></div>
  <div class="stred">
    <button id="tlOtazka" class="hlavne">JE JAVISKO PRIPRAVENÉ?</button>
    <div id="rCaka" class="stav zlta" hidden><div class="big">Otázka odoslaná</div><p>Čakám na signál z javiska…</p></div>
    <button id="tlZrusR" class="zrus" hidden>Zrušiť otázku</button>
    <p class="posledny" id="adresa"></p>
    <p class="posledny" id="posR"></p>
    <div class="spravy">
      <form class="fSprava"><input class="inSprava" maxlength="200" placeholder="Správa javisku…" aria-label="Správa javisku"><button>Poslať</button></form>
      <div class="rychle"><button type="button">Počkajte chvíľu</button><button type="button">Začíname</button><button type="button">Príďte sem, prosím</button></div>
      <p class="moja"></p>
    </div>
    <button class="zrus tlTest">Vyskúšať zvuk</button>
  </div>
</section>

<section id="javisko" class="screen">
  <div class="lista"><span class="rolaMeno">Javisko</span><span class="spoj" id="spojJ"><i></i><span>Pripájam…</span></span>
    <span><button class="zmen">Zmeniť</button></span></div>
  <div class="chyba" id="chybaJ"></div>
  <div class="stred">
    <div id="jKlud" class="klud"><div class="big">Čakám na réžiu</div><p>Nechajte obrazovku zapnutú. Keď sa réžia opýta, celá obrazovka zabliká (a mobil zavibruje). Javisko nikdy nepípa.</p></div>
    <div id="jOdoslane" class="stav zlta" hidden><div class="big">Odoslané ✓</div><p>Čakám, kým réžia potvrdí prijatie…</p></div>
    <p class="posledny" id="posJ"></p>
    <div class="spravy">
      <form class="fSprava"><input class="inSprava" maxlength="200" placeholder="Správa réžii…" aria-label="Správa réžii"><button>Poslať</button></form>
      <div class="rychle"><button type="button">Ešte 2 minúty</button><button type="button">Máme problém</button><button type="button">Príďte sem, prosím</button></div>
      <p class="moja"></p>
    </div>
    <button class="zrus tlTest">Vyskúšať vibrácie</button>
  </div>
</section>

<div id="banner" class="banner" role="alertdialog" aria-live="assertive">
  <small id="bOd"></small>
  <div class="txt" id="bText"></div>
  <button id="tlPrecitane">OK, prečítané</button>
</div>

<div id="alarmJ" class="alarm" role="alertdialog" aria-label="Réžia sa pýta">
  <div class="big">RÉŽIA SA PÝTA:<br>PRIPRAVENÍ?</div>
  <button id="tlPrip">JAVISKO PRIPRAVENÉ</button>
</div>

<div id="alarmR" class="alarm" role="alertdialog" aria-label="Javisko pripravené">
  <div class="big">JAVISKO<br>PRIPRAVENÉ</div>
  <button id="tlPotvrd">PRIJATÉ – POTVRDIŤ</button>
</div>

<script>
{
const $ = id => document.getElementById(id);
const store = { get(k){ try { return localStorage.getItem(k) } catch(e){ return null } }, set(k,v){ try { localStorage.setItem(k,v) } catch(e){} } };

// Priebeh: "nic" (obaja čakajú) → réžia "otazka" → javisko "pripravene" → réžia "prijate" (= koniec, obaja čakajú)
// n = poradové číslo zmeny, aby sa neprepísal novší stav starším
let S = { n: 0, stav: "nic", cas: 0 };
let rola = null, zapisujem = false;
let zvukOn = store.get("dm-zvuk") !== "0";
let ac = null, pipTimer = null, lock = null;

function prijmi(d){
  if (!d || typeof d.n !== "number" || typeof d.stav !== "string") return;
  if (d.n < S.n) return;
  if (d.n === S.n && d.stav === S.stav) return;
  S = { n: d.n, stav: d.stav, cas: +d.cas || 0 };
  kresli();
}

async function zapis(stav){
  const novy = { n: S.n + 1, stav, cas: S.cas };
  prijmi(novy);
  zapisujem = true;
  try {
    const r = await fetch("/zmen?stav=" + stav + "&n=" + novy.n, { method: "POST", cache: "no-store" });
    prijmi(await r.json()); chyba("");
  } catch(e){ chyba("Odoslanie zlyhalo. Je mobil pripojený na Wi-Fi réžie a beží Termux?"); }
  zapisujem = false;
}

function chyba(t){ for (const id of ["chybaJ","chybaR"]) { const el = $(id); el.textContent = t; el.classList.toggle("on", !!t) } }
function spoj(stav, text){ for (const id of ["spojJ","spojR"]) { const el = $(id); el.className = "spoj " + stav; el.lastElementChild.textContent = text } }
function hhmm(ms){ return "" }

function kresli(){
  const s = S.stav;
  const pos = s === "prijate" ? "Posledný priebeh ukončený ✓" : "";
  if (rola === "rezia") {
    $("tlOtazka").hidden = s === "otazka" || s === "pripravene";
    $("rCaka").hidden = s !== "otazka";
    $("tlZrusR").hidden = s !== "otazka";
    $("posR").textContent = pos;
    $("alarmR").classList.toggle("on", s === "pripravene");
    $("alarmJ").classList.remove("on");
    s === "pripravene" ? spustiAlarm() : zastavAlarm();
  }
  if (rola === "javisko") {
    $("jKlud").hidden = s === "pripravene";
    $("jOdoslane").hidden = s !== "pripravene";
    $("posJ").textContent = pos;
    $("alarmJ").classList.toggle("on", s === "otazka");
    $("alarmR").classList.remove("on");
    s === "otazka" ? spustiAlarm() : zastavAlarm();
  }
}

// ---- zvuk a vibrácie ----
function audio(){
  try {
    if (!ac) ac = new (window.AudioContext || window.webkitAudioContext)();
    if (ac.state === "suspended") ac.resume();
  } catch(e){ ac = null }
}
function pip(){
  if (rola !== "rezia" || !zvukOn || !ac) return; // javisko nesmie pípať
  const t0 = ac.currentTime;
  const tony = [[880,0],[1320,0.22],[880,0.44],[1320,0.66]];
  tony.forEach(([f,o]) => {
    const osc = ac.createOscillator(), g = ac.createGain();
    osc.type = "square"; osc.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t0+o);
    g.gain.exponentialRampToValueAtTime(0.35, t0+o+0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t0+o+0.19);
    osc.connect(g).connect(ac.destination); osc.start(t0+o); osc.stop(t0+o+0.2);
  });
}
function vib(){ try { navigator.vibrate && navigator.vibrate([400,150,400,150,400]) } catch(e){} }
function zvon(){ pip(); vib() }
function spustiAlarm(){ if (pipTimer) return; audio(); zvon(); pipTimer = setInterval(zvon, 2000) }
function zastavAlarm(){ clearInterval(pipTimer); pipTimer = null; try { navigator.vibrate && navigator.vibrate(0) } catch(e){} }


// ---- textové správy ----
// SP.rezia = posledná správa od réžie, SP.javisko = od javiska; {id, text, cas, precitane}
const SP = { rezia: null, javisko: null };
const druha = () => rola === "rezia" ? "javisko" : "rezia";
function prijmiSpravu(od, m){
  if (!["rezia","javisko"].includes(od) || !m || typeof m.id !== "number" || typeof m.text !== "string") return;
  const st = SP[od];
  if (st && (m.id < st.id || (m.id === st.id && (st.precitane || !m.precitane)))) return;
  const nova = !st || m.id !== st.id;
  SP[od] = { id: m.id, text: m.text.slice(0, 200), cas: +m.cas || 0, precitane: !!m.precitane };
  kresliSpravy(nova && od === druha() && !m.precitane);
}
function kresliSpravy(upozorni){
  if (!rola) return;
  const prisla = SP[druha()], moja = SP[rola];
  const ukaz = !!(prisla && !prisla.precitane);
  $("bOd").textContent = rola === "rezia" ? "Správa od javiska" : "Správa od réžie";
  $("bText").textContent = ukaz ? prisla.text : "";
  $("banner").classList.toggle("on", ukaz);
  if (ukaz && upozorni) { vib(); pip() }   // pip() na javisku nič nezahrá
  const t = moja ? "Vaša správa: „" + moja.text + "“ – " + (moja.precitane ? "prečítané ✓" : "odoslané, ešte neprečítané") : "";
  document.querySelectorAll(".moja").forEach(p => p.textContent = t);
}
document.querySelectorAll(".fSprava").forEach(f => f.addEventListener("submit", e => {
  e.preventDefault();
  const inp = f.querySelector(".inSprava"), text = inp.value.trim().slice(0, 200);
  if (!text || !rola) return;
  const m = { id: Date.now(), text, cas: Date.now(), precitane: false };
  prijmiSpravu(rola, m); posliSpravu(rola, m); inp.value = "";
}));
document.querySelectorAll(".rychle button").forEach(b => b.addEventListener("click", () => {
  const inp = b.closest(".spravy").querySelector(".inSprava"); inp.value = b.textContent; inp.focus();
}));
$("tlPrecitane").addEventListener("click", () => {
  const od = druha(), m = SP[od]; if (!m) return;
  const p = { ...m, precitane: true };
  prijmiSpravu(od, p); posliSpravu(od, p);
});

// ---- obrazovka nezhasne ----
async function drzObrazovku(){
  try { if ("wakeLock" in navigator && !lock) { lock = await navigator.wakeLock.request("screen"); lock.addEventListener("release", () => lock = null) } } catch(e){}
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && rola) { drzObrazovku(); nacitaj() } });

// ---- voľba roly ----
function nastavRolu(r){
  rola = r; store.set("dm-rola", r || "");
  for (const id of ["volba","javisko","rezia"]) $(id).classList.toggle("on", id === (r || "volba"));
  if (!r) { zastavAlarm(); $("alarmJ").classList.remove("on"); $("alarmR").classList.remove("on"); $("banner").classList.remove("on"); return }
  audio(); drzObrazovku(); kresli(); kresliSpravy(false);
}
$("rJ").addEventListener("click", () => nastavRolu("javisko"));
$("rR").addEventListener("click", () => nastavRolu("rezia"));
document.querySelectorAll(".zmen").forEach(b => b.addEventListener("click", () => nastavRolu(null)));

$("tlOtazka").addEventListener("click", () => { drzObrazovku(); zapis("otazka") });
$("tlZrusR").addEventListener("click", () => zapis("nic"));
$("tlPrip").addEventListener("click", () => { audio(); zastavAlarm(); zapis("pripravene") });
$("tlPotvrd").addEventListener("click", () => { audio(); zastavAlarm(); zapis("prijate") });
document.querySelectorAll(".tlTest").forEach(b => b.addEventListener("click", () => { audio(); const z = zvukOn; zvukOn = true; pip(); zvukOn = z; vib() }));
function zvukText(){ document.querySelectorAll(".tlZvuk").forEach(b => b.textContent = "Zvuk: " + (zvukOn ? "zapnutý" : "vypnutý")) }
document.querySelectorAll(".tlZvuk").forEach(b => b.addEventListener("click", () => { zvukOn = !zvukOn; store.set("dm-zvuk", zvukOn ? "1" : "0"); audio(); zvukText() }));
zvukText();
addEventListener("pointerdown", audio, true);

const ulozena = store.get("dm-rola");
if (ulozena === "javisko" || ulozena === "rezia") nastavRolu(ulozena);

// ---- spojenie so serverom na mobile réžie ----
async function posliSpravu(od, m){
  try {
    await fetch("/sprava?od=" + od, { method: "POST", cache: "no-store", headers: { "Content-Type": "application/json" }, body: JSON.stringify(m) });
    chyba("");
  } catch(e){ chyba("Správa sa neodoslala. Je mobil pripojený na Wi-Fi réžie?") }
}
let posledne = 0;
async function nacitaj(){
  if (zapisujem) return;
  try {
    const r = await fetch("/stav", { cache: "no-store" });
    const d = await r.json(); prijmi(d); if (d.spravy) { prijmiSpravu("rezia", d.spravy.rezia); prijmiSpravu("javisko", d.spravy.javisko) }
    posledne = Date.now(); spoj("ok", "Spojené");
  } catch(e){}
}
setInterval(() => { nacitaj(); if (Date.now() - posledne > 3000) spoj("zle", "Bez spojenia – Wi-Fi réžie / Termux") }, 500);
nacitaj();
fetch("/adresa", { cache: "no-store" }).then(r => r.json()).then(a => {
  if (a && Array.isArray(a.adresy) && a.adresy.length) $("adresa").textContent = "Javisko otvorí: " + a.adresy.map(x => "http://" + x + ":8080").join("  alebo  ");
}).catch(() => {});
}
</script>
</body>
</html>
"""

def adresy():
    """Lokálne IPv4 adresy (hotspot býva 192.168.x.1 alebo 10.x.x.1)."""
    najdene = set()
    try:
        out = subprocess.run(["ip", "-4", "addr"], capture_output=True, text=True, timeout=3).stdout
        najdene.update(re.findall(r"inet (\d+\.\d+\.\d+\.\d+)", out))
    except Exception:
        pass
    try:
        out = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=3).stdout
        najdene.update(re.findall(r"inet (?:addr:)?(\d+\.\d+\.\d+\.\d+)", out))
    except Exception:
        pass
    for ciel in ("192.168.43.255", "10.255.255.255", "172.31.255.255"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((ciel, 1)); najdene.add(s.getsockname()[0]); s.close()
        except Exception:
            pass
    return sorted(a for a in najdene if not a.startswith("127.") and not a.startswith("0."))

class Obsluha(BaseHTTPRequestHandler):
    def _posli(self, kod, typ, telo):
        data = telo.encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        cesta = urlparse(self.path).path
        if cesta == "/stav":
            with zamok:
                self._posli(200, "application/json", json.dumps(stav))
        elif cesta == "/adresa":
            self._posli(200, "application/json", json.dumps({"adresy": adresy()}))
        else:
            self._posli(200, "text/html; charset=utf-8", STRANKA)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/sprava":
            od = (parse_qs(u.query).get("od") or [""])[0]
            try:
                dlzka = min(int(self.headers.get("Content-Length") or 0), 4000)
                m = json.loads(self.rfile.read(dlzka).decode("utf-8"))
                sprava = {"id": int(m["id"]), "text": str(m["text"])[:200], "cas": int(m.get("cas") or 0), "precitane": bool(m.get("precitane"))}
            except Exception:
                self._posli(400, "text/plain", "zla sprava"); return
            if od not in ("rezia", "javisko"):
                self._posli(400, "text/plain", "zla strana"); return
            with zamok:
                stara = stav["spravy"][od]
                if not stara or sprava["id"] > stara["id"] or (sprava["id"] == stara["id"] and sprava["precitane"]):
                    stav["spravy"][od] = sprava
                    print("Sprava od", od + ":", sprava["text"], "(precitane)" if sprava["precitane"] else "", flush=True)
                self._posli(200, "application/json", json.dumps(stav))
            return
        if u.path != "/zmen":
            self._posli(404, "text/plain", "nie"); return
        q = parse_qs(u.query)
        novy = (q.get("stav") or [""])[0]
        try:
            n = int((q.get("n") or ["0"])[0])
        except ValueError:
            n = 0
        with zamok:
            if novy in STAVY and n > stav["n"]:   # starší alebo súbežný príkaz sa ignoruje
                stav.update(n=n, stav=novy)
                print("Stav:", novy, flush=True)
            self._posli(200, "application/json", json.dumps(stav))

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    os.system("termux-wake-lock 2>/dev/null")   # aby Android server neuspal
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Obsluha)
    print("=" * 46)
    print(" Server bezi. Nechaj Termux bezat na pozadi.")
    print(" REZIA otvori:    http://localhost:%d" % PORT)
    for a in adresy():
        print(" JAVISKO otvori:  http://%s:%d" % (a, PORT))
    print(" Zastavenie: Ctrl+C")
    print("=" * 46, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
