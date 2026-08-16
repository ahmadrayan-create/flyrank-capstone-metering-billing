from sqlmodel import create_engine, Session, SQLModel
from app.config import settings
from app import models  # Crucial: registers Tenant and UsageEvent with SQLModel.metadata

engine = create_engine(settings.database_url, echo=True)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session