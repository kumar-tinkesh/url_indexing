"""Imports every module's models so Alembic can see all tables.

New module with models? Add its import here.
"""

from app.db.base import Base  # noqa: F401
from app.modules.activity.models import UrlEvent  # noqa: F401
from app.modules.admin.models import AdminAuditLog  # noqa: F401
from app.modules.ai.models import PageAudit  # noqa: F401
from app.modules.apikeys.models import ApiKey  # noqa: F401
from app.modules.autoindex.models import TrackedUrl  # noqa: F401
from app.modules.credits.models import CreditTransaction  # noqa: F401
from app.modules.gsc.models import GscConnection  # noqa: F401
from app.modules.sites.models import Site  # noqa: F401
from app.modules.submissions.models import Submission, UrlItem  # noqa: F401
from app.modules.users.models import User  # noqa: F401
