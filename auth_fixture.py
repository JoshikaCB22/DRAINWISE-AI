"""Scoped test identity for endpoint unit tests unrelated to authentication."""
from api import app
from accounts import current


def as_user(case, name="fixture", role="admin"):
    app.dependency_overrides[current] = lambda: {"name": name.lower(), "role": role}
    case.addCleanup(app.dependency_overrides.pop, current, None)
