# Deployment: Recherchekarte auf Coolify

Stand: 04.10.2026. Es wird nichts deployt, bevor Dorian ausdrücklich freigibt.

## 1. Überblick

Am Ende steht:
- https://recherche.td-sundermeyer.de, geschützt per Basic Auth (Benutzer und Passwort aus Coolify).
- Persistentes Volume unter `/data`, darin liegt `recherche.db` (SQLite).
- Healthcheck `GET /healthz` (immer offen, ohne Login).
- Coolify baut aus dem privaten GitHub-Repo `td-sundermeyer/recherchekarte` (Branch `main`) mit dem `Dockerfile`.

Aufteilung:

| Dorian | Claude |
|---|---|
| A-Record bei All-Inkl | Application in Coolify anlegen (Projekt „n8n Project“, nach Freigabe) |
| GitHub-App-Zugriff auf das Repo | Domain, Port, Build-Pack, Healthcheck setzen (nach Freigabe) |
| Geheimnisse in Coolify eintragen | Deploy anstoßen (nach Freigabe) und Logs prüfen |
| Einmal selbst durchklicken | Prüfliste lesend abarbeiten, Fehler melden |

Reihenfolge: A (DNS), B (GitHub), dann Claude legt die App an, dann C (Coolify-Einstellungen von Dorian), dann Deploy.

## 2. Schritt A: A-Record bei All-Inkl

1. https://kas.all-inkl.com öffnen und einloggen.
2. Oben „Domain“, dann bei `td-sundermeyer.de` die Aktion „DNS-Einstellungen“ (Bearbeiten).
3. „Neuen DNS-Eintrag erstellen“ mit diesen Werten:
   - Name: `recherche`
   - Typ: `A`
   - Daten: `<SERVER-IP>`
4. Speichern.

Wildcard-Falle: Ohne eigenen Eintrag zeigt `recherche.td-sundermeyer.de` aktuell auf <ALTE-IP> (Wildcard bei All-Inkl). Das ist nicht der Hetzner-Server. Erst wenn der eigene A-Record greift, kann Coolify ein Zertifikat holen.

Prüfen (PowerShell):

```
nslookup recherche.td-sundermeyer.de
```

Es muss im Block „Name: recherche.td-sundermeyer.de“ die Adresse `<SERVER-IP>` stehen. Steht dort noch `<ALTE-IP>`, ist der Eintrag nicht gespeichert oder der Cache alt. Einige Minuten warten und den Befehl wiederholen.

## 3. Schritt B: GitHub-App-Zugriff

Das Repo ist privat. Die Coolify-GitHub-App `td-sundermeyer-coolify` sieht bisher nur `landingpage`.

1. https://github.com/settings/installations öffnen.
2. Bei `td-sundermeyer-coolify` auf „Configure“ klicken.
3. Bei „Repository access“ „Only select repositories“ lassen und `recherchekarte` hinzufügen.
4. Unten auf „Save“ klicken.

Prüfen: Die Seite zeigt unter „Repository access“ jetzt `landingpage` und `recherchekarte`. Sag Claude Bescheid, dann prüft er per Coolify-MCP (`list_github_repositories`), ob die App das Repo sieht.

## 4. Schritt C: Einstellungen in Coolify (Dorian)

Erst starten, wenn Claude meldet, dass die Application angelegt ist. Claude setzt per MCP, soweit möglich: Build Pack Dockerfile, Branch `main`, Port 8000, Domain, Healthcheck. Dorian prüft das und trägt die Geheimnisse ein.

Coolify öffnen: https://coolify.td-sundermeyer.de, Projekt „n8n Project“, Environment „production“, Application `recherchekarte`, Reiter „Configuration“.

### C1. Geheimnisse (Environment Variables)

Reiter „Environment Variables“, „Add“. Drei Variablen anlegen:

| Name | Wert |
|---|---|
| `OPENAI_API_KEY` | der OpenAI-Key (läuft ca. 03.11.2026 ab) |
| `BASIC_AUTH_USER` | frei wählbarer Benutzername |
| `BASIC_AUTH_PASS` | langes Passwort |

- „Runtime Variable“ an lassen. „Build Variable“ aus, die Werte werden nur zur Laufzeit gebraucht.
- Wenn Coolify bei der Variable einen Schloss-Schalter („Locked“) anbietet, aktivieren. Dann wird der Wert nach dem Speichern nicht mehr angezeigt. Der genaue Name des Schalters ist in der Coolify-Doku nicht beschrieben, schau in der Oberfläche nach dem Schloss.
- Wenn das Passwort `$` enthält, „Literal“ einschalten, sonst wird es von Coolify umgedeutet. Einfacher: Passwort ohne `$`.
- Werte nie in den Chat kopieren.

Schon im Dockerfile gesetzt, nicht in Coolify eintragen:
- `DB_PATH=/data/recherche.db`
- `REQUIRE_AUTH=1` (ohne Auth-Variablen liefert die App überall 503, nur `/healthz` bleibt offen)

Optional, mit Default. Nur setzen, wenn du etwas ändern willst:

| Name | Default |
|---|---|
| `EXTRACT_MODEL` | `gpt-5.4-nano` |
| `ESCALATE_MODEL` | `gpt-5.4-mini` |
| `ANSWER_MODEL` | `gpt-5.4-mini` |
| `EMBED_MODEL` | `text-embedding-3-small` |
| `MAX_COST_PER_INVESTIGATION_USD` | `0.25` |
| `MAX_COST_PER_QUESTION_USD` | `0.05` |
| `MAX_TOTAL_COST_USD` | `5.0` (globale Bremse, bei geteiltem Guthaben von 7,82 $ nicht erhöhen) |
| `SEARXNG_URL` | `https://searxng.td-sundermeyer.de` |

### C2. Persistent Storage für /data

Reiter „Persistent Storage“, „Add“, Typ „Volume Mount“ (ohne Source Path, Docker verwaltet den Ort):
- Name: `recherchekarte-data`
- Destination Path: `/data`

Speichern. Das Image legt `/data` mit Besitzer uid 10001 (`appuser`) an. Ein neues, leeres Named Volume übernimmt diese Rechte. Ein Directory Mount auf dem Server gehört dagegen root und führt zu Schreibfehlern, den Typ also nicht wählen.

### C3. Domain, Port, Build

Reiter „General“:
- Build Pack: `Dockerfile`
- Dockerfile Location: `/Dockerfile`, Base Directory: `/`
- Ports Exposes: `8000`
- Domains: `https://recherche.td-sundermeyer.de` (mit `https://`, dann holt Coolify das Let's-Encrypt-Zertifikat)
- Save klicken.

Zum Vergleich die Landingpage-App: Build Pack `dockerfile`, Dockerfile unter `/deploy/Dockerfile`, Base Directory `/`, Domains `https://td-sundermeyer.de` und `https://www.td-sundermeyer.de`, Port 80.

### C4. Healthcheck

Das `Dockerfile` hat schon einen eigenen `HEALTHCHECK` auf `/healthz`. Zusätzlich im Coolify-Reiter „Healthcheck“ (nur wenn Claude es nicht gesetzt hat):
- Enabled: an
- Path: `/healthz`, Port: `8000`, Method: `GET`, Scheme: `http`, Return Code: `200`

Danach „Save“. Deployen löst Claude erst nach deiner Freigabe aus.

## 5. Optional: SearXNG über interne Adresse

Offene Frage, vorerst nicht umsetzen. In Coolify heißt der Dienst `searxng` (UUID `ziz4inydgkxs3ouelpdo19u7`, Projekt „n8n Project“, läuft gesund). Eine interne Adresse kann ich aus den lesenden Daten nicht sicher ableiten. Coolify-Services hängen an eigenen Docker-Netzwerken, die neue App wäre im Standard-Netzwerk und würde den Containernamen nicht auflösen. Es bräuchte die Option „Connect to Predefined Network“ und den genauen Containernamen. Die öffentliche Adresse (Default) funktioniert und ist am 04.10. geprüft. Für die Präsentation so lassen.

## 6. Nach dem Deploy: Prüfliste

1. Healthcheck: im Browser https://recherche.td-sundermeyer.de/healthz öffnen. Erwartet: Antwort ohne Login, Status 200.
2. Startseite https://recherche.td-sundermeyer.de öffnen. Erwartet: Login-Abfrage des Browsers. Mit `BASIC_AUTH_USER` und `BASIC_AUTH_PASS` anmelden.
3. Demo-JSON importieren (Dateien in `demo/`, Anleitung `demo/README.md`). Danach erscheint die Untersuchung in der Liste und der Graph lädt.
4. Eine Folgefrage zur importierten Untersuchung stellen. Erwartet: Antwort mit Quellen in 2 bis 3 Sekunden, Kosten rund 0,5 Cent.
5. Kosten sind sichtbar (Kostenanzeige in der Oberfläche, `llm_calls`).
6. Container neu starten lassen (Claude: `control restart`) und prüfen, dass die importierte Untersuchung noch da ist. Das beweist das Volume.

### Fehlerbilder

| Beobachtung | Ursache | Was tun |
|---|---|---|
| 503 „Zugangsschutz nicht konfiguriert“ | `BASIC_AUTH_USER` oder `BASIC_AUTH_PASS` fehlt oder ist leer | In C1 prüfen, speichern, Application neu starten (Variablen gelten erst nach Neustart). |
| Fehler „unable to open database file“ oder „readonly database“ | Volume gehört nicht uid 10001 | Prüfen, dass C2 ein Volume Mount ohne Source Path ist. Sonst Claude bitten, das Volume per Coolify-Terminal auf uid 10001 zu setzen (Rückfrage nötig). |
| Daten nach Deploy weg | Volume fehlt oder falscher Pfad | C2 prüfen: Destination exakt `/data`. |
| Browser meldet Zertifikatsfehler oder Coolify holt kein Zertifikat | DNS zeigt noch nicht auf <SERVER-IP> | `nslookup` aus Schritt A wiederholen, danach in Coolify „Redeploy“ oder Proxy neu laden lassen. |
| Build schlägt fehl mit „repository not found“ | GitHub-App sieht das Repo nicht | Schritt B prüfen. |
| Antworten mit „Kostengrenze erreicht“ | `MAX_TOTAL_COST_USD` erreicht | Nicht blind erhöhen, erst Kosten in `llm_calls` ansehen und Dorian fragen. |
| Application „unhealthy“ | Container startet nicht | Claude liest Logs über Coolify-MCP (`get_logs`, `get_deployment`). |

## 7. Rückfall: lokal präsentieren

Abbruchkriterium laut `AGENTS.md`: Läuft die Pipeline am Di 06.10. um 18 Uhr nicht durchgängig, wird das Deployment gestrichen.

PowerShell im Projektordner `<Projektordner>`:

```
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Dann http://127.0.0.1:8000 öffnen. Demo-Untersuchung importieren, falls die Datenbank sie nicht schon enthält (Beispiel Batterie):

```
.venv\Scripts\python -m app.cli import demo\batterie.json
```

Direktlinks bei vorhandener Datenbank: http://127.0.0.1:8000/#17 (Batterie), /#8 (TSMC), /#14 (Kamera). Der Import läuft auch über die Oberfläche. Ohne Internet funktioniert die Anzeige und die Folgefrage nicht, eine neue Untersuchung ebenso nicht, deshalb vorher Demo fest importieren.
