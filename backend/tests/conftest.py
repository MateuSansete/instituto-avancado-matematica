import pytest
from app.core.config import settings
from app.core.database import Base
from app.core.deps import get_db
from app.main import app
from app.modules.academic import models as academic_models  # noqa: F401
from app.modules.attendance import models as attendance_models  # noqa: F401
from app.modules.auth import models  # noqa: F401
from app.modules.enrollments import models as enrollment_models  # noqa: F401
from app.modules.finance import models as finance_models  # noqa: F401
from app.modules.students import models as student_models  # noqa: F401
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(settings.TEST_DATABASE_URL, poolclass=NullPool)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
