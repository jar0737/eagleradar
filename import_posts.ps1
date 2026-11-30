$ErrorActionPreference = "Stop"

$env:PYTHONPATH = "src"
$env:DATABASE_URL = "postgresql://eagleradar:eagleradar@127.0.0.1:5432/eagleradar"

& ".\.venv\Scripts\python.exe" -u -m eagleradar.ingest.import_posts

if ($LASTEXITCODE -ne 0) {
    throw "Der Import ist fehlgeschlagen."
}