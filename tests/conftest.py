import os
import tempfile
import uuid
from pathlib import Path

import pytest


_test_database = Path(tempfile.gettempdir()) / f"kashi-ganga-tests-{uuid.uuid4().hex}.sqlite3"
os.environ["DATABASE_URL"] = f"sqlite:///{_test_database.as_posix()}"
os.environ["DEBUG"] = "True"
os.environ["SECRET_KEY"] = "test-only-secret-key-with-sufficient-length"
os.environ["ALLOWED_HOSTS"] = "testserver,localhost,127.0.0.1,kashi-ganga-aarti-app.onrender.com,kashigangaaarti.in,www.kashigangaaarti.in"

from app.database import Base, engine
from app.main import app

Base.metadata.create_all(bind=engine)


@pytest.fixture(autouse=True)
def reset_test_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def pytest_sessionfinish(session, exitstatus):
    app.dependency_overrides.clear()
    engine.dispose()
    try:
        _test_database.unlink(missing_ok=True)
    except OSError:
        pass
