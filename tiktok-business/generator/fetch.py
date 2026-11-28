"""Lädt gemeinfreie Bilder/Clips (Wikimedia Commons: nur Public Domain / CC0; NASA: gemeinfrei).

Query-Syntax (Alternativen mit | trennen, erste mit Treffer gewinnt):
  "brain scan"        -> Commons-Foto
  "nasa:moon surface" -> NASA-Foto
  "nasavid:moon"      -> NASA-Videoclip
  "cvid:ocean waves"  -> Commons-Videoclip (PD/CC0)
"""
import hashlib
import json
import os
import sys
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
UA = "KopfwissenShortsBuilder/1.0 (https://github.com/davidbannach0408/anthropics-claude-code; educational short videos) python-urllib/3"
_last = [0.0]
had_error = [False]  # wurde bei der letzten Suche gesperrt/abgebrochen?


def _throttle(sec=3.0):
    wait = _last[0] + sec - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
FREE = {"pd", "cc0"}
os.makedirs(CACHE, exist_ok=True)


def _get(url, binary=False, tries=3):
    for i in range(max(tries, 9)):
        if "commons.wikimedia.org" in url:
            _throttle()
        elif "wikimedia.org" in url:
            _throttle(1.5)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if binary else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code == 429 and "api.pexels.com" in url and i < 8:
                time.sleep(60)
                continue
            if e.code == 429 and "commons.wikimedia.org" in url and i < 8:
                ra = e.headers.get("retry-after") or "30"  # Wartezeit genau einhalten
                time.sleep(min(120, float(ra) + 2))
                continue
            if i >= tries - 1:
                raise
            time.sleep(10 * (i + 1))
        except Exception:  # noqa
            if i >= tries - 1:
                raise
            time.sleep(3 * (i + 1))


def _cached_json(key, url):
    p = os.path.join(CACHE, "q_" + hashlib.md5(key.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))
    data = _get(url)
    json.dump(data, open(p, "w"))
    return data


def commons(q, video=False):
    ft = "filetype:video" if video else "filetype:bitmap"
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": "6",
        "gsrsearch": f"{q} {ft}", "gsrlimit": "50", "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiextmetadatafilter": "License|LicenseShortName|Artist",
    }
    data = _cached_json("c" + str(video) + q, "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params))
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 999))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("License", {}).get("value", "").lower()
        if lic not in FREE:
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if video:
            if not ii.get("mime", "").startswith("video"):
                continue
            url = ii["url"]
        else:
            if ii.get("mime") not in ("image/jpeg", "image/png") or w < 900 or h < 700:
                continue
            if w / max(h, 1) > 2.2:  # Panoramen/Schriftstücke vermeiden
                continue
            url = _thumb(ii["url"], w)
            if not url:
                continue
        out.append({"url": url, "title": p["title"], "license": md.get("LicenseShortName", {}).get("value", lic),
                    "source": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_"))})
    return _relevant(out, q)


def _thumb(orig, w):
    """Originale werden gesperrt, Vorschaubilder nicht: Standardbreite 1920/1280/960 wählen."""
    for tw in (1920, 1280, 960):
        if w > tw:
            break
    else:
        return None
    if "/commons/" not in orig:
        return None
    base, fname = orig.split("?")[0].rsplit("/", 1)
    return base.replace("/wikipedia/commons/", "/wikipedia/commons/thumb/") + f"/{fname}/{tw}px-{fname}"


def _relevant(cands, q):
    words = [w.lower() for w in q.split() if len(w) > 2]
    def score(c):
        t = c["title"].lower()
        return sum(1 for w in words if w[:max(4, len(w) - 2)] in t)
    bad = ("sheet music", "score", "map", "stamp", "coin", "poster", "logo", "diagram", "manuscript", "letter",
           "document", "page", "book cover", "advert", "label", "flag", "coat of arms", "pdf", "drawing", "sketch",
           "plate", "engraving", "lithograph", "cartoon", "text", "newspaper", "magazine", "quilt", "fabric",
           "textile", "pattern", "embroider", "tapestry", "carpet", "rug", "wallpaper", "album", "game", "toy",
           "console", "for sale", "market", "food", "dish", "recipe", "frozen", "saam", "bpt6k", "words and music",
           "song", "sheet", "partition", "noten", "furniture", "courgetti", "barnstar", "homeless", "icon", "award", "symbol", "emblem", "badge", "svg")
    cands = [c for c in cands if not any(b in c["title"].lower() and b not in q.lower() for b in bad)]
    good = [c for c in cands if score(c) >= len(words)]
    good.sort(key=lambda c: -score(c))
    return good


def nasa(q, video=False):
    mt = "video" if video else "image"
    data = _cached_json("n" + mt + q, "https://images-api.nasa.gov/search?" + urllib.parse.urlencode({"q": q, "media_type": mt}))
    out = []
    for it in data.get("collection", {}).get("items", [])[:25]:
        d = it.get("data", [{}])[0]
        nid = d.get("nasa_id")
        if not nid:
            continue
        bad = ("promo", "trailer", "teaser", "psa", "interview", "briefing", "conference", "webinar", "talk", "news",
               "podcast", "lecture", "logo", "countdown", "tour", "q&a", "event", "explained", "update")
        if video and any(b in d.get("title", "").lower() for b in bad):
            continue
        people = ("student", "children", "kids", "visitor", "event", "celebrat", "festival", "outreach", "exhibit",
                  "ceremony", "family", "school", "teacher", "award", "guest", "public", "booth", "fair", "workshop",
                  "participant", "intern", "team", "engineers", "employees", "crowd", "attend", "raw image",
                  "spectrometer", "graph", "chart", "map of", "instrument")
        txt = (d.get("title", "") + " " + (d.get("description") or "")[:400]).lower()
        if not video and any(b in txt for b in people) and not any(b in q.lower() for b in people):
            continue
        tech = ("mockup", "mock-up", "training", "trainer", "test", "hardware", "assembly", "clean room", "cleanroom",
                "model", "simulator", "diagram", "chart", "graph", "poster", "logo", "portrait", "headshot", "press",
                "interview", "wheel", "raw", "panorama", "processing", "vehicle assembly", "mission control", "patch")
        if any(b in d.get("title", "").lower() for b in tech) and not any(b in q.lower() for b in tech):
            continue
        coll = it.get("href")
        out.append({"collection": coll, "nasa_id": nid, "title": d.get("title", nid), "license": "NASA (gemeinfrei)",
                    "source": f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", "video": video,
                    "desc": (d.get("description") or "")[:300]})
    rel = _relevant(out, q)
    return rel + [c for c in out if c not in rel]


def _resolve_nasa(c):
    files = _cached_json("coll" + c["collection"], c["collection"].replace("http://", "https://"))
    files = [f.replace("http://", "https://").replace(" ", "%20") for f in files]
    sufs = ("~medium.mp4", "~small.mp4", "~mobile.mp4") if c["video"] else ("~large.jpg", "~orig.jpg")
    return [f for suf in sufs for f in files if f.lower().endswith(suf)]


def download(url, ext):
    p = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ext)
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        data = _get(url, binary=True, tries=2)
        open(p, "wb").write(data)
    return p


def probe_ok(path, video):
    if not video:
        try:
            from PIL import Image
            with Image.open(path) as im:
                return im.width >= 900 and im.height >= 700
        except Exception:
            return False
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", path], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
        return float(j["format"]["duration"]) >= 3 and j["streams"][0]["height"] >= 360
    except Exception:
        return False


def pexels(q, video=False):
    """Pexels (kostenlose Nutzung, keine Namensnennung nötig). Key wird vom Proxy eingefügt."""
    base = "https://api.pexels.com/videos/search?" if video else "https://api.pexels.com/v1/search?"
    url = base + urllib.parse.urlencode({"query": q, "per_page": "15", "orientation": "portrait"})
    data = _cached_json("px" + str(video) + q, url)
    out = []
    if video:
        for it in data.get("videos", []):
            files = [f for f in it.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("height")]
            files = [f for f in files if 1280 <= max(f["height"], f["width"]) <= 2000] or files
            if not files or it.get("duration", 0) < 4:
                continue
            f = sorted(files, key=lambda f: -f["height"])[0]
            out.append({"url": f["link"], "title": f"Pexels Video {it['id']} ({it.get('user', {}).get('name', '')})",
                        "license": "Pexels-Lizenz (frei nutzbar)", "source": it.get("url", "")})
    else:
        for it in data.get("photos", []):
            src = it.get("src", {})
            u = (src.get("original") or "").split("?")[0] + "?auto=compress&cs=tinysrgb&h=2200"
            if (it.get("height") or 0) < 1500:
                continue
            out.append({"url": u, "title": f"Pexels Foto {it['id']}: {it.get('alt', '')[:60]}",
                        "license": "Pexels-Lizenz (frei nutzbar)", "source": it.get("url", "")})
    return out


def fetch(query, used):
    had_error[0] = False
    """Liefert dict(path, video, title, license, source) oder None. `used` = Set bereits verwendeter URLs."""
    for alt in [a.strip() for a in query.split("|") if a.strip()]:
        kind, q = ("commons", alt)
        for pre in ("nasavid:", "nasa:", "cvid:", "pxv:", "px:"):
            if alt.startswith(pre):
                kind, q = pre[:-1], alt[len(pre):]
        try:
            if kind == "px":
                cands, video = pexels(q), False
            elif kind == "pxv":
                cands, video = pexels(q, video=True), True
            elif kind == "commons":
                cands, video = commons(q), False
            elif kind == "cvid":
                cands, video = commons(q, video=True), True
            else:
                video = kind == "nasavid"
                cands = nasa(q, video=video)
        except Exception as e:  # noqa
            had_error[0] = True
            print("  Suche fehlgeschlagen:", alt, e, file=sys.stderr, flush=True)
            continue
        for c in cands[:5]:
            try:
                urls = _resolve_nasa(c) if "collection" in c else [c["url"]]
            except Exception:
                continue
            if c["source"] in used:
                continue
            for url in urls:
                ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or (".mp4" if video else ".jpg")
                try:
                    path = download(url, ext)
                except Exception as e:  # noqa
                    had_error[0] = True
                    print("  Download fehlgeschlagen:", url[:120], e, file=sys.stderr, flush=True)
                    continue
                if not probe_ok(path, video):
                    continue
                used.add(c["source"])
                return {"path": path, "video": video, "title": c["title"], "license": c["license"], "source": c["source"]}
    return None


if __name__ == "__main__":
    import sys
    r = fetch(sys.argv[1], set())
    print(json.dumps(r, indent=1, ensure_ascii=False))
