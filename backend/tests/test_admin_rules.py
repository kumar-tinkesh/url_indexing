"""Unit tests for admin safety rules (DB calls stubbed)."""

from unittest.mock import MagicMock

import pytest

from app.modules.admin import service
from app.modules.admin.models import AdminAuditLog
from app.modules.admin.schemas import AdminUserUpdateIn
from app.modules.users.models import Role, User


def _user(id, role=Role.USER, active=True):
    return User(id=id, email=f"u{id}@example.com", role=role, is_active=active,
                permissions={"google_submit": True, "api_access": False}, max_batch_size=500)


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture(autouse=True)
def other_admins(monkeypatch):
    """How many *other* active admins exist; tests change it via the returned dict."""
    state = {"n": 1}
    monkeypatch.setattr(service, "_other_active_admins", lambda _db, exclude_id: state["n"])
    return state


def _update(db, admin, target, **changes):
    return service.update_user(db, admin, target, AdminUserUpdateIn(**changes))


def test_cannot_block_or_demote_self(db):
    admin = _user(1, Role.ADMIN)
    with pytest.raises(service.AdminActionError, match="block your own"):
        _update(db, admin, admin, is_active=False)
    with pytest.raises(service.AdminActionError, match="own admin role"):
        _update(db, admin, admin, role="user")


def test_last_admin_protected(db, other_admins):
    admin, other = _user(1, Role.ADMIN), _user(2, Role.ADMIN)
    other_admins["n"] = 0
    with pytest.raises(service.AdminActionError, match="last active admin"):
        _update(db, admin, other, is_active=False)
    with pytest.raises(service.AdminActionError, match="last active admin"):
        _update(db, admin, other, role="user")
    other_admins["n"] = 1
    _update(db, admin, other, role="user")  # allowed when another admin exists
    assert other.role == Role.USER


def test_unknown_permission_rejected(db):
    with pytest.raises(service.AdminActionError, match="Unknown permission"):
        _update(db, _user(1, Role.ADMIN), _user(2), permissions={"fly": True})


def test_changes_are_audited_and_noops_are_not(db):
    admin, target = _user(1, Role.ADMIN), _user(2)
    _update(db, admin, target, is_active=False, permissions={"api_access": True, "google_submit": True},
            max_batch_size=100)
    log = db.add.call_args.args[0]
    assert isinstance(log, AdminAuditLog)
    assert log.changes == {
        "is_active": [True, False],
        "permissions.api_access": [False, True],  # google_submit unchanged -> not logged
        "max_batch_size": [500, 100],
    }
    assert target.permissions == {"google_submit": True, "api_access": True}

    db.reset_mock()
    _update(db, admin, target, is_active=False, max_batch_size=100)  # nothing changes
    db.add.assert_not_called()
    db.commit.assert_not_called()
