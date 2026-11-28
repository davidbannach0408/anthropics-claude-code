"""Erzeugt UPLOAD_MONAT1.md (Posting-Plan) und QUELLEN.md (Bildnachweise)."""
import json
import os

from scripts_v2 import V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
clean = lambda s: s.replace("[", "").replace("]", "")
times = ["19:00", "12:30", "19:00", "07:30", "19:00", "12:30", "18:00"]
days = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

L = ["# Upload-Plan: Monat 1 (@kopfwissen)", "",
     "30 Videos, **eins pro Tag**. Reihenfolge = Themen-Mix (Weltall, Psychologie, Tiere, Geschichte, KI, Motivation).",
     "Uhrzeiten sind Startwerte (DE). Nach 2 Wochen in TikTok-Analytics prüfen, wann deine Follower aktiv sind, und anpassen.", "",
     "**Bei jedem Upload:**",
     "1. Video aus `videos_monat1/` hochladen.",
     "2. Beschreibung unten kopieren und einfügen.",
     "3. *Weitere Optionen → KI-generierte Inhalte* **einschalten**.",
     "4. Optional einen Trend-Sound aus der TikTok-Bibliothek auf ca. 5–10 % Lautstärke darunterlegen. Die Original-Musik bleibt hörbar.",
     "5. In der ersten Stunde **jeden Kommentar beantworten**.", "",
     "Tipp: Mehrere Videos vorab planen über TikTok Studio (tiktok.com/tiktokstudio) → Hochladen → Planen.", ""]
for i, v in enumerate(V):
    d = i % 7
    L += ["---", "", f"## Tag {i + 1} · {days[d]} · {times[d]} Uhr", "",
          f"**Datei:** `videos_monat1/{v['slug']}.mp4`", "",
          "**Beschreibung:**", "```", v["caption"], "```", "",
          "<details><summary>Sprechertext (optional, für TikTok Text-zu-Sprache)</summary>", ""]
    L += [f"- {clean(b[0])}" for b in v["beats"]]
    L += ["", "</details>", ""]
open(os.path.join(ROOT, "UPLOAD_MONAT1.md"), "w").write("\n".join(L) + "\n")

Q = ["# Bildnachweise", "",
     "Alle Bilder und Clips sind **gemeinfrei (Public Domain) oder CC0**. Quellen: Wikimedia Commons (nur Dateien mit Lizenz PD/CC0) und NASA (Werke der US-Regierung sind gemeinfrei).",
     "Eine Namensnennung ist rechtlich nicht nötig. Diese Liste dient deiner Dokumentation.", "",
     "Hinweis: NASA-Material darf nicht so verwendet werden, als würde die NASA dich oder ein Produkt unterstützen. Das NASA-Logo bitte nicht verwenden.", ""]
for v in V:
    p = os.path.join(HERE, "cache", f"media_{v['slug']}.json")
    if not os.path.exists(p):
        continue
    Q += [f"## {v['slug']}", ""]
    seen = set()
    for m in json.load(open(p)):
        if m and m["source"] not in seen:
            seen.add(m["source"])
            Q.append(f"- [{m['title'].replace('File:', '')}]({m['source']}) – {m['license']}")
    Q.append("")
open(os.path.join(ROOT, "QUELLEN.md"), "w").write("\n".join(Q) + "\n")
print("docs ok")
