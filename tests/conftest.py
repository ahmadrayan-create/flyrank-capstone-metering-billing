import pytest
from sqlmodel import create_engine, SQLModel, Session
from sqlmodel.pool import StaticPool
from app.models import *  # Ensure all models are registered

@pytest.fixture(name="session")
def session_fixture():
    # Create an in-memory SQLite engine for fast, isolated testing
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session