"""Lädt für alle Videos die Medien und speichert die Zuordnung in cache/media_<slug>.json."""
import json
import time
import os
import sys

import fetch as fetch_mod
from fetch import CACHE, fetch
from scripts_v2 import V

USE_PEXELS = os.environ.get("USE_PEXELS") == "1"
GENERIC = ["nasa:nebula", "nasa:galaxy", "nature landscape", "nasa:earth from space"]


def run(v):
    out = os.path.join(CACHE, f"media_{v['slug']}.json")
    if os.path.exists(out):
        return
    used, media = set(), []
    commons_left = 7
    for bi, (text, query, _) in enumerate(v["beats"]):
        if USE_PEXELS and not query.startswith("nasa"):
            first = query.split("|")[0].split(":")[-1]
            query = (f"pxv:{first}|px:{first}|" if bi % 2 == 0 else f"px:{first}|pxv:{first}|") + query
        is_nasa = query.startswith("nasa")
        if True:  # jede Szene bekommt ein eigenes Bild
            m = fetch(query, used)
            for _ in range(2):  # bei Sperre (429) kurz warten und erneut versuchen
                if m is not None or not fetch_mod.had_error[0]:
                    break
                time.sleep(45)
                m = fetch(query, used)
        else:
            m = None
        if m is None:  # nichts Passendes: vorheriges Bild weiterverwenden (mit neuem Zoom)
            m = next((x for x in reversed(media) if x), None)
        print(f"{v['slug']} | {query[:40]:40} -> {m and m['title'][:50]}", flush=True)
        media.append(m)
    for i, m in enumerate(media):  # Lücken am Anfang mit dem nächsten Treffer füllen
        if m is None:
            media[i] = next((x for x in media[i:] if x), None)
    json.dump(media, open(out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for v in sorted(V, key=lambda v: -sum(b[1].startswith("nasa") for b in v["beats"])):  # NASA-lastige zuerst
        if not wanted or v["slug"] in wanted:
            run(v)
