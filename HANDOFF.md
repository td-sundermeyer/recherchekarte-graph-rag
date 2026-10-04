# Übergabe Recherchekarte

Stand: 2026-10-04 | Zuletzt: Claude Code

## Zustand
- Etappe 0 erledigt: Regeldateien, Unteragenten, Doku-Gerüst, Git-Repo angelegt.
- Kein Anwendungscode bisher.

## Geprüft
- SearXNG liefert JSON (`format=json`, 29 Treffer, Engines bing und google cse).
- `OPENAI_API_KEY` als Benutzer-Variable gesetzt, Modellliste abrufbar. Vorhanden: gpt-5.4-nano, gpt-5.4-mini, text-embedding-3-small.
- gh angemeldet als `td-sundermeyer`.
- `recherche.td-sundermeyer.de` zeigt noch per All-Inkl-Wildcard auf <ALTE-IP>. Eigener A-Record fehlt.

## Entscheidungen aus dem Startgespräch (04.10.)
- Repo `td-sundermeyer/recherchekarte` privat: freigegeben.
- Subdomain `recherche.td-sundermeyer.de`: freigegeben. A-Record setzt Dorian bis Di.
- Basic-Auth-Passwort setzt Dorian selbst in Coolify.
- Thema egal, Tool bleibt generisch. Test mit Batteriezellen, Demo-Thema später frei wählbar.
- Kein OpenAI-Budget nötig: prepaid ohne Auto-Aufladung (7,82 $, geteilt). Key läuft ca. 03.11.2026 ab.
- Dorian ist immer wieder erreichbar.

## Nächster Schritt
Etappe 1: Machbarkeitstest als CLI (Frage, SearXNG, Abruf, Abschnitte, Extraktion, Gate, Kanten plus Kosten).
Erfolg: mindestens 15 belegte Kanten, Gate-Quote mindestens 60 %, Kosten unter 10 Cent pro Lauf.

## Offen bei Dorian
- A-Record `recherche` auf <SERVER-IP> bei All-Inkl (bis Di).
- Thema Mo mit Trainerteam abstimmen.

## Später (nicht in Version 1)
- (leer)
