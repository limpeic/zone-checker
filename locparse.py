"""Pull a latitude and longitude out of text a user pastes.

Understands: plain coordinates ("-6.28, 106.24"), Google Maps links (long ones
and short maps.app.goo.gl ones), and geo: links.
"""
import re
import urllib.parse
import urllib.request
from urllib.error import URLError

# Short links must be followed to find the real address. Only these hosts are
# ever contacted, so the server can't be tricked into visiting other sites.
SHORT_HOSTS = {"maps.app.goo.gl", "goo.gl"}
ALLOWED_HOSTS = SHORT_HOSTS | {"www.google.com", "google.com", "maps.google.com"}

N = r"(-?\d{1,3}\.\d+)"  # a decimal number such as -6.284415
URL_PATTERNS = [
    re.compile(rf"!3d{N}!4d{N}"),                                   # exact pin in a place link
    re.compile(rf"[?&](?:q|query|ll|destination|center)={N},\s*{N}"),  # ?q=lat,lon
    re.compile(rf"@{N},{N}"),                                       # map view centre
    re.compile(rf"geo:{N},{N}"),                                    # geo:lat,lon
]
PLAIN = re.compile(rf"{N}\s*[,;\s]\s*{N}")
URL = re.compile(r"https?://[^\s<>\"']+")


class LocationError(Exception):
    pass


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).hostname not in ALLOWED_HOSTS:
            raise URLError("redirected to a site that is not allowed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def resolve_short_link(url):
    """Follow a short Google Maps link and return the final address."""
    opener = urllib.request.build_opener(_SafeRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with opener.open(req, timeout=10) as resp:
        return resp.geturl()


def _valid(lat, lon):
    return -90 <= lat <= 90 and -180 <= lon <= 180


def _from_url(url):
    text = urllib.parse.unquote(url)
    for pattern in URL_PATTERNS:
        m = pattern.search(text)
        if m and _valid(float(m.group(1)), float(m.group(2))):
            return float(m.group(1)), float(m.group(2))
    return None


def extract_coordinates(text):
    """Return (lat, lon) from pasted text, or raise LocationError."""
    text = (text or "").strip()
    if not text:
        raise LocationError("Paste a Google Maps link or coordinates first.")
    if len(text) > 2000:
        raise LocationError("That text is too long.")

    urls = URL.findall(text)
    for url in urls:
        found = _from_url(url)
        if found:
            return found
        host = urllib.parse.urlparse(url).hostname
        if host in SHORT_HOSTS:
            try:
                found = _from_url(resolve_short_link(url))
            except (URLError, OSError, ValueError):
                raise LocationError("Could not open that short link. Try the long link, or paste the coordinates.")
            if found:
                return found

    if not urls:
        m = PLAIN.search(text)
        if m and _valid(float(m.group(1)), float(m.group(2))):
            return float(m.group(1)), float(m.group(2))

    raise LocationError("Could not find coordinates in that text. Use a Google Maps link or numbers like -6.28, 106.24.")
