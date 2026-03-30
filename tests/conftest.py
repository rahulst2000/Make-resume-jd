import pytest
import uuid
from pathlib import Path

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-key"
    db_path = Path(app.root_path) / f"test_resume_ranker_{uuid.uuid4().hex}.db"
    app.config["DATABASE_PATH"] = str(db_path)

    with app.test_client() as client:
        yield client

    if db_path.exists():
        try:
            db_path.unlink()
        except PermissionError:
            pass
