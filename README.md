# Python Link Shortener

A lightweight URL shortener built with Flask and SQLite. Create short links, redirect visitors, and view click statistics.

## Features
- Create short links with optional custom codes
- Redirect short codes to their original URLs
- Track total clicks and last-clicked timestamps
- SQLite storage; no external database required
- Basic URL validation and duplicate-code handling

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
``
Open http://127.0.0.1:5000.

## API
- `POST /api/shorten` JSON: `{"url":"https://example.com","code":"optional"}`
- `GET /<code>` redirects
- `GET /api/stats/<code>` returns click statistics

## Configuration
Set `BASE_URL` to the public base URL when deploying. Set `PORT` to change the local port.

## Safety
Use only for links you are authorized to share. This demo does not include authentication or abuse protection and should be placed behind appropriate controls before public production use.

## License
MIT