"""One-time connections. Everything secret (your device app's ID and secret, the login token, an AI key)
goes into the operating system's credential store. Nothing is written into this folder.

  python -m app.connect       log in to the device named by `source` in config.toml
  python -m app.connect ai    store the key for the AI provider named in [ai] and test it
"""
import base64
import getpass
import hashlib
import importlib
import secrets
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from app import coach, vault
from app.run import settings

REDIRECT = "http://localhost:8765/callback"


def device(name):
    if name == "sample":
        raise SystemExit('config.toml still says source = "sample". Change it to your device first, e.g. "whoop" or "fitbit".')
    src = importlib.import_module(f"app.sources.{name}")
    print(f"Connect {src.NAME}\n\n{src.SETUP}\n  {REDIRECT}\n")
    client_id = input("Client ID: ").strip()
    if not client_id:  # an empty answer must never replace a login that works
        raise SystemExit("\nNo Client ID was entered, so nothing was changed. Run this again when you have it.")
    secret = getpass.getpass("Client Secret (stays hidden as you paste, then press Enter): ").strip()
    if len(set(secret)) < 5:  # e.g. a row of asterisks copied from a hidden field
        raise SystemExit("\nThat isn't the real secret: it looks like the starred-out version. Reveal the Client Secret "
                         "(or use its copy button), then run this again.")
    print(f"  Got it: {len(secret)} characters.")
    vault.put(f"{name}_client_id", client_id)
    vault.put(f"{name}_client_secret", secret)

    state = secrets.token_hex(4)  # WHOOP wants exactly eight characters
    got = {}
    # PKCE, for devices that ask for it: a one-off secret whose fingerprint goes with the login and which is
    # then shown with the token request, proving both came from this program.
    proof = secrets.token_urlsafe(48)
    fingerprint = base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest()).rstrip(b"=").decode()
    pkce = getattr(src, "PKCE", False)

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in query.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h2>Done. You can close this tab and go back to the black window.</h2>")

        def log_message(self, *_):
            pass

    server = HTTPServer(("localhost", 8765), Callback)  # listens on this computer only
    webbrowser.open(src.AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": vault.get(f"{name}_client_id"), "redirect_uri": REDIRECT, "response_type": "code",
        "scope": src.SCOPES, "state": state, **getattr(src, "AUTH_EXTRA", {}),
        **({"code_challenge": fingerprint, "code_challenge_method": "S256"} if pkce else {})}))
    print(f"\nYour browser is opening {src.NAME}. Log in and press Allow...")
    while "code" not in got and "error" not in got:
        server.handle_request()
    server.server_close()

    if "error" in got or got.get("state") != state:
        raise SystemExit(f"{src.NAME} login didn't complete: {got.get('error_description') or got.get('error') or 'state mismatch'}")
    try:
        src.token_request({"grant_type": "authorization_code", "code": got["code"], "redirect_uri": REDIRECT,
                           **({"code_verifier": proof} if pkce else {})})
    except RuntimeError as err:
        raise SystemExit(f"\n{src.NAME} refused the login: {err}\n"
                         "Usually the Client ID or Client Secret doesn't match the app. Run this again and paste both fresh.\n"
                         f"The secret you pasted was {len(secret)} characters long. If the real one is shorter, it went in "
                         "twice: paste it once, then press Enter, even though nothing shows on screen.")
    print(f"\n{src.NAME} is connected. You can now use 'Start Morning Run'.")


def ai(cfg):
    provider = cfg.get("provider", "claude")
    print(f"Connect the AI coach: {provider}\n")
    if provider != "claude-code":  # Claude Code uses its own sign-in
        key = getpass.getpass("API key (stays hidden as you paste, then press Enter.\n"
                              "Press Enter alone to keep the key already stored): ").strip()
        if key:
            vault.put(f"{provider}_api_key", key)
    print("\nAsking it a test question (nothing about you is sent)...")
    try:
        ok = coach.ask(cfg, 'Reply with exactly this and nothing else: {"ok": true}') == {"ok": True}
    except Exception as err:
        raise SystemExit(f"\nThat didn't work: {err}\nCheck the key, and the provider and model lines under [ai] in config.toml.")
    print("The AI coach is connected." if ok else "It answered, but not in the form asked for. Try a different model under [ai].")
    if cfg.get("mode") != "api":
        print(f'Note: config.toml has mode = "{cfg.get("mode")}", so it won\'t be asked each morning until that says "api".')


if __name__ == "__main__":
    ai(settings()["ai"]) if sys.argv[1:] == ["ai"] else device(settings()["source"])
