import re
from urllib.parse import urlsplit

_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


class InvalidDomain(ValueError):
    pass


def normalize_domain(raw: str) -> str:
    """'https://WWW.Example.com/path' -> 'www.example.com'. Raises InvalidDomain."""
    s = raw.strip().lower()
    if not s:
        raise InvalidDomain("Domain is required")
    if "://" not in s:
        s = "http://" + s
    try:
        host = (urlsplit(s).hostname or "").rstrip(".")
        host = host.encode("idna").decode("ascii")  # unicode domains -> punycode
    except (ValueError, UnicodeError):
        raise InvalidDomain("Invalid domain") from None

    labels = host.split(".")
    if (
        len(host) > 253
        or len(labels) < 2
        or not all(_LABEL.match(label) for label in labels)
        or labels[-1].isdigit()  # rejects IPv4 addresses
    ):
        raise InvalidDomain("Enter a domain like example.com")
    return host
