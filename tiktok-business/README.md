# TikTok-Business: „Wissen in 60 Sekunden“ (faceless, KI-gestützt)

Ein Kanal ohne Gesicht mit deutschen Kurzvideos aus vier Nischen, die sich nachweislich gut teilen und speichern lassen:
**Selbstverbesserung · KI-Tipps · Psychologie · Wissenschafts-Fakten / „Was wäre, wenn …“**

> Ehrlich vorab: Niemand kann garantieren, dass ein Video viral geht oder Geld bringt. Was funktioniert, ist **Masse und Regelmäßigkeit** (1–3 Videos täglich über mehrere Monate) und das Weitermachen mit den Formaten, die messbar laufen. Dieses Paket gibt dir den Startbestand und eine Maschine, mit der du beliebig viele weitere Videos erzeugst.

---

## 1. Was im Paket ist

| Ordner/Datei | Inhalt |
|---|---|
| `videos_monat1/*.mp4` | **30 Videos für Monat 1** (eins pro Tag): echte Bilder und Clips, schnelle Schnitte, Zoom-Effekte, Emojis, Wort-für-Wort-Text, Soundeffekte, eigene Musik |
| `UPLOAD_MONAT1.md` | **Posting-Plan:** Tag, Uhrzeit, Beschreibung mit Hashtags und Sprechertext |
| `QUELLEN.md` | Nachweis aller Bilder und Clips (nur gemeinfrei/CC0) |
| `profilbild/` | Profilbilder |
| `generator/` | Videos selbst erzeugen: Texte in `scripts_v2.py` → `python3 run_all.py` |
| `videos/` | (alt) erste 5 Videos im einfachen Stil. Sie werden durch `videos_monat1/` ersetzt |

**Warum 63 Sekunden?** Das TikTok **Creator Rewards Program** bezahlt nur Videos, die **länger als 1 Minute** sind.

## 2. In 10 Minuten startklar

1. **Account anlegen** (am besten neues Handy-Konto, kein VPN). Name: **@kopfwissen**, Anzeigename: *Kopfwissen | 1 Minute schlauer 🧠*.
2. **Auf Business- oder Creator-Konto umstellen:** Profil → ☰ → Einstellungen → Konto. Bio: *„Täglich 1 Minute schlauer 🧠 | KI · Psychologie · Fakten“*
3. **Konto 3–5 Tage „aufwärmen“:** täglich 20–30 Minuten in deiner Nische scrollen, liken, kommentieren. So lernt der Algorithmus deine Zielgruppe.
4. **Video hochladen:** `+` → Hochladen → Video wählen → optional **Text → Text-zu-Sprache** (Sprechertext aus `UPLOAD_PAKET.md`) → Beschreibung + Hashtags einfügen.
5. **Wichtig: „KI-generierter Inhalt“ einschalten** (Weitere Optionen → Inhalte offenlegen). TikTok verlangt diese Kennzeichnung. Wer sie weglässt, riskiert eine geringere Reichweite oder gelöschte Videos.
6. Optional einen **Trend-Sound** aus der TikTok-Bibliothek darunterlegen und auf ca. 10 % Lautstärke stellen. Das hilft der Reichweite oft.

## 3. Posting-Plan

- **1–3 Videos pro Tag**, feste Zeiten (DE: ca. **7:00, 12:30, 19:00 Uhr**).
- Videos auch als **Instagram Reels** und **YouTube Shorts** hochladen. Das ist dasselbe Material mit dreifacher Reichweite. Lade die Original-MP4 hoch, nicht die TikTok-Datei mit Wasserzeichen.
- Nach 2 Wochen: Welche Nische hat die meisten **Speicherungen und Wiedergabezeit**? Davon mehr produzieren, den Rest reduzieren.
- Jeden Kommentar in den ersten 60 Minuten beantworten. Fragen aus Kommentaren werden zum nächsten Video („Antwort auf @…“).

## 4. Wie das Geld reinkommt

| Einnahmequelle | Voraussetzung | Realistisch |
|---|---|---|
| **TikTok Creator Rewards** | 18+, 10.000 Follower, 100.000 Aufrufe in 30 Tagen, Videos > 1 min | grob ca. 0,40–1 € pro 1.000 qualifizierte Aufrufe, je nach Nische |
| **Digitales Produkt** (z. B. „100 KI-Prompts für Alltag & Job“ als PDF, 7–15 €) | Link in Bio (Stan Store, Gumroad, Digistore24) | Höchste Marge, ab dem ersten Follower möglich |
| **Affiliate** (Bücher zu Psychologie/Produktivität, KI-Tools) | Amazon-PartnerNet / Partnerprogramme der Tools | Provision pro Verkauf |
| **TikTok Shop Affiliate** | je nach Land ab ca. 1.000–5.000 Follower | Produkte im Video verlinken |
| **Brand Deals** | ab ca. 10.000 engagierten Followern | 50–500 € pro Video |

**Empfohlene Reihenfolge:** Ab Tag 1 posten. Ab etwa 1.000 Followern ein Prompt-PDF in der Bio anbieten (passt direkt zu Video 02). Ab 10.000 Followern Creator Rewards und Brand Deals.

## 5. Weitere Videos erzeugen

```bash
cd generator
# In scripts.py ein neues Video anlegen (hook, scenes, cta, caption, theme)
python3 render.py 06_mein_neues_video
```

Ideen für die nächsten 20 Videos: Was wäre, wenn die Erde aufhört sich zu drehen? · 5 Spar-Hacks für Studenten · Warum wir prokrastinieren · 3 KI-Tools für Schüler · Körpersprache-Fakten · Warum Zucker süchtig macht (mit Quellen!) · Der 2-Minuten-Trick gegen Aufschieben · Wie viel Wasser brauchst du wirklich?

**Regel für Fakten-Videos:** Jeden Fakt vor dem Posten kurz gegenprüfen. Falsche Fakten bringen negative Kommentare und schaden langfristig dem Kanal.

## 6. Hinweise zu den Videos

- Die Musik wurde vom Skript selbst synthetisiert. Es gibt also **keine Urheberrechtsprobleme**.
- `@kopfwissen` ist als dezentes Wasserzeichen und im Abspann eingebaut (Name ändern: `HANDLE` in `generator/render.py`).
- Der Text liegt in der Bildmitte. So verdecken die TikTok-Buttons rechts und die Caption unten nichts.
- In dieser Umgebung war keine KI-Sprachausgabe verfügbar. Nutze deshalb die **eingebaute TikTok-Stimme** (kostenlos, wirkt nativ) oder sprich selbst ein.

## 7. Profilbild

Im Ordner `profilbild/` liegen drei Varianten (1080×1080 PNG). `vorschau.png` zeigt sie rund zugeschnitten, so wie TikTok sie anzeigt.
- **A – Gehirn** (blau, gelber Ring): neutral und passt zu jedem Kanalnamen. *Empfehlung.*
- **B – Monogramm „K“**: nur zusammen mit dem Namen **@kopfwissen**.
- **C – Gehirn + „60s“**: passt zu Namen wie **@einminuteschlauer** oder **@wissenin60**.

Dasselbe Bild auf TikTok, Instagram und YouTube verwenden, damit man den Kanal überall wiedererkennt.
