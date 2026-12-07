import re
from urllib.parse import urlparse

_DOMAIN = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def normalize_domain(value: str) -> str | None:
    """Return a bare lower-case domain from a URL or domain string, or None if it is not a valid domain."""
    v = (value or "").strip().lower()
    if not v:
        return None
    if "://" not in v:
        v = "//" + v
    host = urlparse(v).hostname or ""
    host = host.rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host if _DOMAIN.match(host) else None
