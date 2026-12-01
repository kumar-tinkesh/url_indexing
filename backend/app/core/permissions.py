"""Per-user permission keys. Admin turns these on/off for each user."""

from enum import StrEnum


class Permission(StrEnum):
    GOOGLE_SUBMIT = "google_submit"
    BING_SUBMIT = "bing_submit"
    INDEX_CHECK = "index_check"
    GSC_CONNECT = "gsc_connect"
    API_ACCESS = "api_access"
    AI_TOOLS = "ai_tools"


# Shown in the admin panel. Order = display order.
PERMISSION_INFO: dict[str, tuple[str, str]] = {
    Permission.GOOGLE_SUBMIT: ("Google submit", "Submit URLs to the Google Indexing API"),
    Permission.BING_SUBMIT: ("Bing / Yandex submit", "Submit URLs via IndexNow"),
    Permission.INDEX_CHECK: ("Index checks", "Automatic and manual index status checks"),
    Permission.GSC_CONNECT: ("Search Console sitemaps", "List and submit sitemaps for Google-verified sites"),
    Permission.API_ACCESS: ("API access", "Create API keys and use the API"),
    Permission.AI_TOOLS: ("AI page checks", "'Why not indexed?' and AI page audits (uses credits)"),
}

# Applied to every new user.
DEFAULT_PERMISSIONS: dict[str, bool] = {
    Permission.GOOGLE_SUBMIT: True,
    Permission.BING_SUBMIT: True,
    Permission.INDEX_CHECK: True,
    Permission.GSC_CONNECT: True,
    Permission.API_ACCESS: False,
    Permission.AI_TOOLS: True,
}

DEFAULT_MAX_BATCH_SIZE = 500
MAX_BATCH_SIZE_LIMIT = 10_000
