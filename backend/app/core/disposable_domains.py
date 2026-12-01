"""Common throwaway-email domains, blocked at signup when BLOCK_DISPOSABLE_EMAILS=true.

Not exhaustive; extend as abuse shows up.
"""

DISPOSABLE_DOMAINS = frozenset({
    "yopmail.com", "yopmail.fr", "yopmail.net", "mailinator.com", "guerrillamail.com",
    "guerrillamail.net", "guerrillamail.org", "sharklasers.com", "grr.la", "10minutemail.com",
    "10minutemail.net", "temp-mail.org", "tempmail.com", "tempmail.net", "tempmailo.com",
    "throwawaymail.com", "trashmail.com", "trashmail.de", "getnada.com", "nada.email",
    "dispostable.com", "maildrop.cc", "mailnesia.com", "mintemail.com", "mohmal.com",
    "fakeinbox.com", "spamgourmet.com", "emailondeck.com", "moakt.com", "tempr.email",
    "discard.email", "mailcatch.com", "inboxkitten.com", "burnermail.io", "spam4.me",
    "cool.fr.nf", "jetable.fr.nf", "courriel.fr.nf", "mvrht.net", "1secmail.com",
})


def is_disposable(email: str) -> bool:
    return email.rsplit("@", 1)[-1].lower() in DISPOSABLE_DOMAINS
