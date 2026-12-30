"""Web requests, in one place so the device plug-ins and the AI coach share the same certificate handling."""
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request

# Company networks often inspect web traffic with their own certificate, and Python 3.13's new
# strict mode rejects many of those. Certificates and host names are still verified; only the
# extra strictness is switched off.
TLS = ssl.create_default_context()
TLS.verify_flags &= ~ssl.VERIFY_X509_STRICT


def call(url, body=None, headers=None, timeout=60):
    """GET, or POST when a body is given (a dict goes as JSON, bytes go as they are). -> the parsed JSON reply.
    A refusal from the other end is raised as a RuntimeError that carries its status and its explanation."""
    as_json = isinstance(body, dict)
    req = urllib.request.Request(url, json.dumps(body).encode() if as_json else body, {
        "User-Agent": "recovery-dashboard", **({"Content-Type": "application/json"} if as_json else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=TLS) as r:
            return json.load(r)
    except urllib.error.HTTPError as err:
        why = err.read().decode(errors="replace")[:300]
        raise RuntimeError(f"{urllib.parse.urlsplit(url).hostname} answered {err.code}: {why}") from err
