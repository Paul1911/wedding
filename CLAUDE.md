# Regeln für dieses Repo
`main` ist die echte Website (GitHub Pages). Das Repo ist öffentlich: keine Gästenamen, Links/Codes, Schlüssel, Datum oder Ort.

Bei jeder Änderung:
1. Auf einem Branch arbeiten, nie direkt auf `main`.
2. Für jede neue Funktion und jeden behobenen Fehler einen Test ergänzen, der ohne die Änderung fehlschlägt.
3. `pytest` ausführen (`pip install -r tests/requirements.txt`). Alles muss grün sein. Tests nicht löschen oder abschwächen, um grün zu werden; ändert sich ein Verhalten absichtlich, Paul das sagen.
4. Branch pushen und warten, bis der GitHub-Workflow „Tests“ (Chromium + WebKit/iPhone) grün ist.
5. Erst nach Pauls ausdrücklichem „Go“ nach `main` übernehmen, danach den Job „live“ prüfen.

Tests nutzen erfundene Gäste und ein nachgebautes Script (`tests/backend.py`). Ändert sich das echte Apps Script, den Nachbau mitziehen.
