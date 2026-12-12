#!/usr/bin/env python
# Kobra GUI - themed printer dashboard (port 7137)
# Themes are JSON files fetched from GitHub Pages (or any URL) and cached
# locally, so the GUI keeps working without internet.
import json, os, re, time
try:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.request import Request, urlopen
    from urllib.error import URLError
    from urllib.parse import urlparse, parse_qs
except ImportError:  # python2 on older images
    from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer
    from urllib2 import Request, urlopen, URLError
    from urlparse import urlparse, parse_qs

PORT = int(os.environ.get("KOBRA_GUI_PORT", "7137"))
MOONRAKER = os.environ.get("MOONRAKER_URL", "http://127.0.0.1:7125")
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
# Rinkhals writes Manage apps settings to <app>.config next to the app dir:
# /useremain/home/rinkhals/apps/kobra-gui.config . That file is the source
# of truth and is re-read on every request, so changing the theme on the
# printer screen works without restarting the app.
CONFIG_FILE = os.environ.get("KOBRA_GUI_CONFIG", APP_ROOT + ".config")
THEME_CACHE = os.path.join(APP_ROOT, "theme_cache.json")
THEMES_CACHE = os.path.join(APP_ROOT, "themes_cache.json")
DEFAULT_INDEX = "https://zylet-1.github.io/kobra-gui/themes.json"
THEME_IDS = ["geometry-dash", "fortnite", "skibidi", "minecraft", "roblox",
             "neon-night", "clean-light", "custom"]
_last_fetch = {"url": None, "time": 0}

# Built-in theme, used when GitHub Pages is unreachable and no cache exists.
DEFAULT_THEME = {
    "id": "geometry-dash",
    "name": "Geometry Dash",
    "description": "Neon blue-green on dark, glowing edges, square buttons",
    "colors": {
        "background": "#050a1f", "surface": "#0b1e4b", "accent": "#00ffcc",
        "accent2": "#00a2ff", "text": "#eafff8", "muted": "#7fb8d8",
    },
    "font": "Orbitron",
    "radius": 4,
    "glow": True,
    "gradient": "linear-gradient(160deg,#050a1f,#0a2a6b 60%,#003d33)",
    "background_image": None,
}

APPS = [
    ("Kobra Sleep", 7130), ("STL AutoPrint", 7131), ("Kobra Panel", 7132),
    ("Kobra Files", 7133), ("Kobra Temps", 7134), ("Kobra ACE", 7135),
    ("Kobra Notify", 7136),
]

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")
FONT_RE = re.compile(r"^[A-Za-z0-9 ]{1,40}$")
GRADIENT_RE = re.compile(r"^[A-Za-z0-9#(),.% \-]{1,200}$")


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    try:
        with open(path, "w") as f:
            json.dump(obj, f, indent=2)
    except Exception:
        pass


def load_settings():
    """Settings from the Rinkhals Manage apps config file (re-read live)."""
    s = load_json(CONFIG_FILE, {})
    if not isinstance(s, dict):
        s = {}
    theme = s.get("theme") or "geometry-dash"
    if theme not in THEME_IDS:
        theme = "geometry-dash"
    return {
        "theme": theme,
        "themes_url": s.get("themes_url") or DEFAULT_INDEX,
        "custom_theme_url": s.get("custom_theme_url") or "",
        # aliases used by the web settings page
        "themes_index_url": s.get("themes_url") or DEFAULT_INDEX,
        "theme_url": s.get("custom_theme_url") or "",
    }


def save_settings(updates):
    s = load_json(CONFIG_FILE, {})
    if not isinstance(s, dict):
        s = {}
    s.update(updates)
    save_json(CONFIG_FILE, s)
    return load_settings()


def desired_theme_url(settings):
    if settings["theme"] == "custom":
        return settings["custom_theme_url"] or None
    index = settings["themes_url"]
    if index.endswith("themes.json"):
        return index[:-len("themes.json")] + "themes/" + settings["theme"] + ".json"
    return index.rstrip("/") + "/themes/" + settings["theme"] + ".json"


def publish_report(theme):
    """Status shown in Manage apps (report property)."""
    try:
        d = "/tmp/rinkhals/apps"
        if not os.path.isdir(d):
            os.makedirs(d)
        save_json(os.path.join(d, "kobra-gui.config"),
                  {"status": "Theme: %s - http://PRINTER-IP:%d/"
                             % (theme["name"], PORT)})
    except Exception:
        pass


def fetch_json(url, timeout=6):
    req = Request(url, headers={"User-Agent": "Kobra-GUI/1.0"})
    with urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def sanitize_theme(t):
    """Keep only safe values; fall back to the default theme per-field."""
    if not isinstance(t, dict):
        return dict(DEFAULT_THEME)
    out = dict(DEFAULT_THEME)
    out["colors"] = dict(DEFAULT_THEME["colors"])
    if isinstance(t.get("name"), str) and t["name"].strip():
        out["name"] = t["name"].strip()[:60]
    if isinstance(t.get("id"), str):
        out["id"] = re.sub(r"[^a-z0-9\-]", "", t["id"].lower())[:40]
    if isinstance(t.get("description"), str):
        out["description"] = t["description"][:200]
    colors = t.get("colors") or {}
    if isinstance(colors, dict):
        for k in out["colors"]:
            v = colors.get(k)
            if isinstance(v, str) and COLOR_RE.match(v.strip()):
                out["colors"][k] = v.strip()
    if isinstance(t.get("font"), str) and FONT_RE.match(t["font"].strip()):
        out["font"] = t["font"].strip()
    try:
        out["radius"] = max(0, min(40, int(t.get("radius", out["radius"]))))
    except Exception:
        pass
    out["glow"] = bool(t.get("glow", out["glow"]))
    g = t.get("gradient")
    out["gradient"] = g if (isinstance(g, str) and GRADIENT_RE.match(g)
                            and "url" not in g.lower()) else None
    img = t.get("background_image")
    out["background_image"] = img if (isinstance(img, str)
                                      and img.startswith(("http://", "https://"))
                                      and '"' not in img and "'" not in img
                                      and "(" not in img) else None
    return out


def current_theme():
    """Theme chosen in Manage apps; fetched from Pages and cached locally."""
    settings = load_settings()
    url = desired_theme_url(settings)
    cached = load_json(THEME_CACHE, None) or {}
    if url and cached.get("url") != url:
        # fetch at most once a minute per URL so a dead network stays fast
        now = time.time()
        if _last_fetch["url"] != url or now - _last_fetch["time"] > 60:
            _last_fetch.update({"url": url, "time": now})
            try:
                theme = sanitize_theme(fetch_json(url))
                save_json(THEME_CACHE, {"url": url, "theme": theme})
                publish_report(theme)
                return theme
            except Exception:
                pass  # fall through to cache / default
    if cached.get("theme"):
        theme = sanitize_theme(cached["theme"])
    else:
        theme = dict(DEFAULT_THEME)
    publish_report(theme)
    return theme


def get_themes_index():
    """Theme list from GitHub Pages, with local cache fallback."""
    settings = load_settings()
    url = settings.get("themes_index_url") or DEFAULT_INDEX
    try:
        data = fetch_json(url)
        themes = data.get("themes") if isinstance(data, dict) else data
        if isinstance(themes, list):
            save_json(THEMES_CACHE, {"themes": themes})
            return {"ok": True, "source": url, "themes": themes}
        raise ValueError("themes.json has no themes list")
    except Exception as e:
        cached = load_json(THEMES_CACHE, None)
        if cached and isinstance(cached.get("themes"), list):
            return {"ok": True, "source": "cache", "themes": cached["themes"],
                    "warning": str(e)}
        return {"ok": False, "source": url, "themes": [], "error": str(e)}


def apply_theme_url(url):
    theme = sanitize_theme(fetch_json(url))
    save_json(THEME_CACHE, {"url": url, "theme": theme})
    _last_fetch.update({"url": url, "time": time.time()})
    # keep Manage apps in sync: known theme id, otherwise "custom"
    theme_id = theme.get("id")
    if theme_id in THEME_IDS and url.endswith("/themes/" + theme_id + ".json"):
        save_settings({"theme": theme_id})
    else:
        save_settings({"theme": "custom", "custom_theme_url": url})
    publish_report(theme)
    return theme


def moonraker(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(MOONRAKER + path, data=data,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode())


def get_status():
    try:
        q = ("extruder&heater_bed&print_stats&display_status&virtual_sdcard"
             "&mmu")
        res = moonraker("/printer/objects/query?" + q)["result"]["status"]
    except Exception as e:
        return {"ok": False, "error": str(e)}
    ps = res.get("print_stats", {}) or {}
    info = ps.get("info", {}) or {}
    ace = []
    mmu = res.get("mmu", {}) or {}
    for g in (mmu.get("gates") or []):
        if isinstance(g, dict):
            mat = g.get("material") or ""
            ace.append({"material": mat or None, "color": g.get("color")})
    prog = (res.get("display_status", {}) or {}).get("progress") or 0
    return {
        "ok": True,
        "state": ps.get("state", "?"),
        "filename": ps.get("filename"),
        "progress": round(prog * 100, 1),
        "layer": info.get("current_layer"),
        "total_layers": info.get("total_layer"),
        "nozzle": round((res.get("extruder", {}) or {}).get("temperature", 0), 1),
        "nozzle_target": (res.get("extruder", {}) or {}).get("target", 0),
        "bed": round((res.get("heater_bed", {}) or {}).get("temperature", 0), 1),
        "bed_target": (res.get("heater_bed", {}) or {}).get("target", 0),
        "ace": ace,
        "active_tool": mmu.get("tool"),
    }


ACTIONS = {
    "pause": ("/printer/print/pause", {}),
    "resume": ("/printer/print/resume", {}),
    "cancel": ("/printer/print/cancel", {}),
    "heaters_off": ("/printer/gcode/script", {"script": "M104 S0\nM140 S0"}),
}


def theme_css(theme):
    c = theme["colors"]
    font = theme["font"]
    font_link = ""
    if font.lower() not in ("sans-serif", "serif", "monospace", "system"):
        font_link = ('<link rel="stylesheet" href="https://fonts.googleapis.com'
                     '/css2?family=' + font.replace(" ", "+")
                     + ':wght@400;700&display=swap">')
    glow = ("box-shadow:0 0 14px " + c["accent"] + "66, inset 0 0 8px "
            + c["accent"] + "33;") if theme["glow"] else ""
    bg = theme["gradient"] or c["background"]
    if theme["background_image"]:
        bg = "url(\"" + theme["background_image"] + "\") center/cover fixed, " + bg
    css = """
:root{--bg:%(bg)s;--surface:%(surface)s;--accent:%(accent)s;--accent2:%(accent2)s;
--text:%(text)s;--muted:%(muted)s;--radius:%(radius)dpx}
*{box-sizing:border-box}body{font-family:'%(font)s',sans-serif;background:%(bgcss)s;
color:var(--text);max-width:640px;margin:20px auto;padding:0 16px;min-height:90vh}
h1{color:var(--accent);text-shadow:0 0 12px var(--accent)}
.card{background:var(--surface);border:2px solid var(--accent);border-radius:var(--radius);
padding:16px;margin:12px 0;%(glow)s}
button,.btn{font-family:inherit;font-size:16px;font-weight:700;padding:12px 18px;margin:4px;
border:2px solid var(--accent);border-radius:var(--radius);cursor:pointer;
background:var(--accent2);color:#fff;text-decoration:none;display:inline-block}
button:hover,.btn:hover{filter:brightness(1.2)}
.pause{background:#f5a623}.resume{background:#2ecc71}.cancel{background:#e74c3c}
.heat{background:#555}.big{font-size:30px;font-weight:700;color:var(--accent)}
.muted{color:var(--muted)}table{width:100%%}td{padding:3px 0}
.bar{height:18px;background:#00000055;border:1px solid var(--accent);
border-radius:var(--radius);overflow:hidden}
.bar>div{height:100%%;background:linear-gradient(90deg,var(--accent2),var(--accent));
transition:width .5s}
.slot{display:inline-block;border:1px solid var(--accent);border-radius:var(--radius);
padding:6px 10px;margin:3px}.dot{display:inline-block;width:12px;height:12px;
border-radius:50%%;border:1px solid #fff;vertical-align:-1px;margin-right:5px}
input,select{font-family:inherit;font-size:15px;padding:10px;width:100%%;margin:6px 0;
border-radius:var(--radius);border:1px solid var(--accent);
background:#00000033;color:var(--text)}
a{color:var(--accent)}
""" % {"bg": c["background"], "surface": c["surface"], "accent": c["accent"],
       "accent2": c["accent2"], "text": c["text"], "muted": c["muted"],
       "radius": theme["radius"], "font": font, "bgcss": bg, "glow": glow}
    return font_link, css


def dashboard_page():
    theme = current_theme()
    font_link, css = theme_css(theme)
    apps = "".join(
        '<a class="btn" href="#" onclick="go(%d);return false">%s</a>' % (p, n)
        for n, p in APPS)
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kobra GUI</title>%(font_link)s<style>%(css)s</style></head><body>
<h1>Kobra GUI</h1>
<p class="muted">Theme: <b>%(theme_name)s</b> &middot; <a href="/settings">Theme settings</a></p>
<div class="card" id="status">Loading…</div>
<div class="card">
<button class="pause" onclick="act('pause','Pause the print?')">Pause</button>
<button class="resume" onclick="act('resume','Resume the print?')">Resume</button>
<button class="cancel" onclick="act('cancel','Really cancel the print?')">Cancel print</button>
<button class="heat" onclick="act('heaters_off','Turn off the heaters?')">Heaters off</button>
<p class="muted" id="msg"></p></div>
<div class="card"><h3>Kobra Tools apps</h3>%(apps)s</div>
<script>
function go(port){location.href='http://'+location.hostname+':'+port+'/';}
function act(a,q){if(!confirm(q))return;
fetch('/action',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({action:a})}).then(r=>r.json())
.then(d=>{document.getElementById('msg').textContent=d.ok?'OK: '+a:'Error: '+(d.error||'');refresh();})
.catch(e=>document.getElementById('msg').textContent='Error: '+e);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){
return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function refresh(){fetch('/status').then(r=>r.json()).then(d=>{
 var el=document.getElementById('status');
 if(!d.ok){el.innerHTML='<b>No connection to Moonraker</b><br><span class="muted">'
   +esc(d.error||'')+'</span>';return;}
 var ace=(d.ace||[]).map(function(s,i){
   var col=s&&s.color?'<span class="dot" style="background:#'+esc(String(s.color).slice(0,6))+'"></span>':'';
   return '<span class="slot">'+col+'Slot '+(i+1)+': '+esc(s&&s.material?s.material:'empty')+'</span>';
 }).join('');
 el.innerHTML='<div class="big">'+esc(d.state)+'</div><table>'
 +'<tr><td>Nozzle</td><td>'+d.nozzle+' °C / '+d.nozzle_target+' °C</td></tr>'
 +'<tr><td>Bed</td><td>'+d.bed+' °C / '+d.bed_target+' °C</td></tr>'
 +'<tr><td>File</td><td>'+esc(d.filename||'-')+'</td></tr>'
 +'<tr><td>Layer</td><td>'+(d.layer||'-')+' / '+(d.total_layers||'-')+'</td></tr></table>'
 +'<p>Progress: '+d.progress+'%%</p><div class="bar"><div style="width:'+d.progress+'%%"></div></div>'
 +'<h3>ACE Pro</h3>'+ace;
}).catch(e=>document.getElementById('status').textContent='Error: '+e);}
refresh();setInterval(refresh,3000);
</script></body></html>""" % {"font_link": font_link, "css": css, "apps": apps,
                              "theme_name": theme["name"]}


def settings_page():
    theme = current_theme()
    settings = load_settings()
    font_link, css = theme_css(theme)
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kobra GUI settings</title>%(font_link)s<style>%(css)s</style></head><body>
<h1>Theme settings</h1>
<p><a href="/">&larr; Back to dashboard</a></p>
<p class="muted">You can also change the theme on the printer screen:
Rinkhals <b>Manage apps</b> &rarr; <b>Kobra GUI</b> &rarr; settings icon.
Both places save to the same config file.</p>
<div class="card"><h3>Pick a theme from GitHub Pages</h3>
<p class="muted">Current theme: <b>%(theme_name)s</b></p>
<select id="themes"><option>Loading themes…</option></select>
<button onclick="applySelected()">Apply theme</button>
<p class="muted" id="themesMsg"></p></div>
<div class="card"><h3>Your own theme URL</h3>
<p class="muted">Paste a link to a theme JSON file (your own GitHub Pages or anywhere).</p>
<input id="customUrl" placeholder="https://you.github.io/my-themes/theme.json"
 value="%(theme_url)s">
<button onclick="applyCustom()">Apply custom theme</button></div>
<div class="card"><h3>Themes list URL (themes.json)</h3>
<input id="indexUrl" value="%(index_url)s">
<button onclick="saveIndex()">Save and reload list</button>
<p class="muted" id="msg"></p></div>
<script>
var themeList=[];
function loadThemes(){fetch('/themes').then(r=>r.json()).then(d=>{
 themeList=d.themes||[];
 var sel=document.getElementById('themes');sel.innerHTML='';
 themeList.forEach(function(t,i){var o=document.createElement('option');
  o.value=i;o.textContent=t.name+(t.description?' - '+t.description:'');sel.appendChild(o);});
 document.getElementById('themesMsg').textContent=d.ok?
  ('Loaded '+themeList.length+' themes from '+d.source):('Error: '+(d.error||''));
}).catch(e=>document.getElementById('themesMsg').textContent='Error: '+e);}
function post(body){return fetch('/settings',{method:'POST',
 headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 .then(r=>r.json());}
function done(d){document.getElementById('msg').textContent=
 d.ok?'Saved. Reloading…':'Error: '+(d.error||'');
 if(d.ok)setTimeout(function(){location.href='/';},600);}
function applySelected(){var t=themeList[document.getElementById('themes').value];
 if(!t||!t.url)return;post({theme_url:t.url}).then(done);}
function applyCustom(){var u=document.getElementById('customUrl').value.trim();
 if(!u)return;post({theme_url:u}).then(done);}
function saveIndex(){post({themes_index_url:document.getElementById('indexUrl').value.trim()})
 .then(function(d){done(d);loadThemes();});}
loadThemes();
</script></body></html>""" % {"font_link": font_link, "css": css,
                              "theme_name": theme["name"],
                              "theme_url": settings.get("theme_url", ""),
                              "index_url": settings.get("themes_index_url",
                                                        DEFAULT_INDEX)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, page):
        body = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self.send_html(dashboard_page())
        elif path == "/settings":
            self.send_html(settings_page())
        elif path == "/status":
            self.send_json(get_status())
        elif path == "/themes":
            self.send_json(get_themes_index())
        elif path == "/theme":
            self.send_json(current_theme())
        else:
            self.send_json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length).decode("utf-8") if length else ""
            if "application/json" in (self.headers.get("Content-Type") or ""):
                data = json.loads(raw) if raw else {}
            else:
                data = dict((k, v[0]) for k, v in parse_qs(raw).items())
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, 400)
            return
        if path == "/action":
            action = data.get("action")
            if action not in ACTIONS:
                self.send_json({"ok": False, "error": "unknown action"}, 400)
                return
            api_path, payload = ACTIONS[action]
            try:
                moonraker(api_path, payload)
                self.send_json({"ok": True, "action": action})
            except Exception as e:
                self.send_json({"ok": False, "error": str(e)})
        elif path == "/settings":
            try:
                result = {"ok": True}
                if data.get("themes_index_url") or data.get("themes_url"):
                    save_settings({"themes_url": data.get("themes_url")
                                   or data["themes_index_url"]})
                if data.get("theme_url"):
                    result["theme"] = apply_theme_url(data["theme_url"])
                self.send_json(result)
            except Exception as e:
                self.send_json({"ok": False, "error": str(e)})
        else:
            self.send_json({"ok": False, "error": "not found"}, 404)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
