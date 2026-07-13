"""Local stand-in for blackore.ai, used by ``--env mock``.

Serves:
- ``/pricing`` — the static replica in pricing.html (ROI calculator);
- every page registered in data/pages.json — rendered from a shared
  template (nav + heading + blurb + footer), so adding a page to the
  registry automatically gives the mock environment that page too;
- ``/health`` — a JSON endpoint for the API-layer tests.
"""

import http.server
import json
from pathlib import Path

MOCK_DIR = Path(__file__).parent
PAGES = json.loads((MOCK_DIR.parent / "data" / "pages.json").read_text())
PAGES_BY_PATH = {entry["path"]: entry for entry in PAGES}


def _first_alternative(pattern: str) -> str:
    """The mock satisfies a registry regex by rendering its first branch."""
    return pattern.split("|")[0].strip()


def _render_page(entry: dict) -> bytes:
    nav = " | ".join(
        f'<a href="{p["path"]}">{p["name"]}</a>' for p in PAGES
    )
    heading = _first_alternative(entry["heading_pattern"]).title()
    blurb = (
        f"Mock content about {', '.join(entry['content_keywords'])} "
        f"for the Black Ore test suite."
    )
    form = ""
    if entry.get("expect_form"):
        form = (
            '<form action="/schedule-a-call" method="post">'
            '<label for="email">Work email</label>'
            '<input type="email" id="email" name="email">'
            '<button type="submit">Request a demo</button>'
            "</form>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>{_first_alternative(entry["title_pattern"]).title()} | Black Ore (mock)</title></head>
<body>
  <header><nav>{nav}</nav></header>
  <main>
    <h1>{heading}</h1>
    <p>{blurb}</p>
    {form}
  </main>
  <footer>© Black Ore (mock) · <a href="/privacy-policy">Privacy</a> · <a href="/terms-of-service">Terms</a></footer>
</body>
</html>"""
    return html.encode()


SECURITY_HEADERS = {
    # The mock models the security posture the real site is tested against
    # (see tests/security/). Keep in sync with the expectations there.
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'",
}


class MockSiteHandler(http.server.SimpleHTTPRequestHandler):
    # Don't advertise server software/versions (tests/security checks this).
    server_version = "BlackOreMock"
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(MOCK_DIR), **kwargs)

    def end_headers(self):
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path == "/health":
            self._send(
                json.dumps({"status": "ok", "service": "black-ore-mock"}).encode(),
                "application/json",
            )
        elif path == "/pricing":
            self._send((MOCK_DIR / "pricing.html").read_bytes(), "text/html")
        elif path in PAGES_BY_PATH:
            self._send(_render_page(PAGES_BY_PATH[path]), "text/html")
        else:
            super().do_GET()

    def _send(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass
