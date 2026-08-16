# app/database.py
from sqlmodel import create_engine, Session, SQLModel
from app.config import settings
from app import models  # Crucial: registers models with SQLModel.metadata

# Set echo=False for clean logs, and add pool_pre_ping to handle dropped connections safely
engine = create_engine(settings.database_url, echo=False, pool_pre_ping=True)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session