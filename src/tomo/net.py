"""Careful downloads: public http(s) addresses only, size and time limits, robots.txt, verified certificates.

No cookies, no saved logins and no tokens are ever sent, except a GitHub token that a
maintainer passes on purpose through TOMO_GITHUB_TOKEN.
"""
import http.client
import ipaddress
import json
import os
import socket
import ssl
import urllib.error
import urllib.request
import urllib.robotparser
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__

AGENT = "tomo-registry/%s (+https://github.com/medevilunknown/TOMO)" % __version__
LIMIT = 3_000_000
SYSTEM_CAS = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt")


class NetError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _public(ip):
    ip = ipaddress.ip_address(ip.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_global and not ip.is_multicast


def _connect(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None, **_):
    """Resolve once, refuse private addresses, then connect to the address that was checked."""
    host, port = address
    proxies = {urlsplit(p).hostname for p in urllib.request.getproxies().values() if "://" in p}
    error = None
    for family, kind, proto, _name, target in socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM):
        if host not in proxies and not _public(target[0]):
            raise NetError("Refused: %s is a private or local address" % host)
        sock = socket.socket(family, kind, proto)
        try:
            if timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                sock.settimeout(timeout)
            sock.connect(target)
            return sock
        except OSError as e:
            error = e
            sock.close()
    raise error or OSError("no address for %s" % host)


class _HTTP(http.client.HTTPConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = _connect


class _HTTPS(http.client.HTTPSConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = _connect


@lru_cache(None)
def _tls():
    context = ssl.create_default_context()
    if not context.cert_store_stats()["x509_ca"]:
        # Python from python.org on macOS starts without certificates. Use the system's list; never skip the check.
        found = next((p for p in SYSTEM_CAS if Path(p).is_file()), None)
        if found:
            context.load_verify_locations(found)
    return context


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_HTTP, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_HTTPS, req, context=_tls())


class _Redirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlsplit(newurl).netloc != urlsplit(req.full_url).netloc:
            new.headers.pop("Authorization", None)
        return new


def check_url(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise NetError("Only http and https addresses are allowed: %s" % url[:100])
    if parts.username or parts.password:
        raise NetError("Addresses with a user name or password are refused")
    if parts.port not in (None, 80, 443):
        raise NetError("Only the standard web ports are allowed")
    return url


def fetch(url, limit=LIMIT, timeout=15, accept="*/*", data=None, token=None):
    """Return (final url, content type, bytes). Raises NetError with a readable reason."""
    check_url(url)
    headers = {"User-Agent": AGENT, "Accept": accept}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    opener = urllib.request.build_opener(_HTTPHandler, _HTTPSHandler, _Redirect)
    try:
        with opener.open(urllib.request.Request(url, data=data, headers=headers), timeout=timeout) as r:
            body = r.read(limit + 1)
            if len(body) > limit:
                raise NetError("The page is larger than %d MB" % (limit // 1_000_000))
            return r.geturl(), r.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as e:
        raise NetError("%s answered HTTP %d" % (urlsplit(url).hostname, e.code), e.code)
    except urllib.error.URLError as e:
        if isinstance(e.reason, NetError):
            raise e.reason
        if isinstance(e.reason, ssl.SSLCertVerificationError):
            raise NetError("The certificate of %s could not be verified. Install your system's CA certificates. TOMO never skips this check." % urlsplit(url).hostname)
        raise NetError("Could not reach %s: %s" % (urlsplit(url).hostname, e.reason))
    except (OSError, http.client.HTTPException) as e:
        raise NetError("Could not read %s: %s" % (urlsplit(url).hostname, e))


def get_json(url, **kw):
    try:
        return json.loads(fetch(url, accept="application/json", **kw)[2].decode("utf8"))
    except ValueError:
        raise NetError("%s did not answer with JSON" % urlsplit(url).hostname)


@lru_cache(256)
def _robots(origin):
    parser = urllib.robotparser.RobotFileParser()
    try:
        parser.parse(fetch(origin + "/robots.txt", limit=500_000, timeout=10)[2].decode("utf8", "replace").splitlines())
    except NetError as e:
        # A missing file allows reading. A refusal or a broken server does not.
        if e.status and 400 <= e.status < 500 and e.status not in (401, 403, 429):
            parser.allow_all = True
        else:
            parser.disallow_all = True
    return parser


def allowed(url):
    parts = urlsplit(check_url(url))
    return _robots("%s://%s" % (parts.scheme, parts.netloc)).can_fetch(AGENT, url)


def github_token():
    return os.environ.get("TOMO_GITHUB_TOKEN") or None
