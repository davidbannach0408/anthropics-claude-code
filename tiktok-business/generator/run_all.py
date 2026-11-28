"""Lädt Medien (seriell) und rendert parallel, sobald ein Video vollständig ist."""
import os
import subprocess
import sys
import time

from scripts_v2 import V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "videos_monat1")
PAR = int(sys.argv[1]) if len(sys.argv) > 1 else 3
fetcher = subprocess.Popen([sys.executable, "fetch_all.py"], cwd=HERE,
                           stdout=open("/tmp/claude-0/fetch_all.log", "a"), stderr=open("/tmp/claude-0/fetch_all.err", "a"))
def missing():
    return [v["slug"] for v in V if not os.path.exists(os.path.join(OUT, v["slug"] + ".mp4"))]


todo = missing()
running = {}
retried = set()
while todo or running:
    if not todo and not running:
        break
    for slug, p in list(running.items()):
        if p.poll() is not None:
            print("gerendert:", slug, "rc", p.returncode, flush=True)
            del running[slug]
            if p.returncode != 0 and slug not in retried:  # einmal neu versuchen
                retried.add(slug)
                todo.append(slug)
    while todo and len(running) < PAR:
        ready = [s for s in todo if os.path.exists(os.path.join(HERE, "cache", f"media_{s}.json"))]
        if not ready:
            break
        s = ready[0]
        todo.remove(s)
        running[s] = subprocess.Popen([sys.executable, "render2.py", s], cwd=HERE,
                                      stdout=open(f"/tmp/claude-0/render_{s}.log", "w"), stderr=subprocess.STDOUT)
    if fetcher.poll() is not None and todo and not running and not any(
            os.path.exists(os.path.join(HERE, "cache", f"media_{s}.json")) for s in todo):
        print("Fetcher beendet, fehlende Medien für:", todo, flush=True)
        break
    time.sleep(5)
print("alles fertig", flush=True)
