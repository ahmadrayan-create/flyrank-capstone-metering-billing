from typing import Generator
from fastapi import Header, HTTPException, status
from sqlmodel import Session
from app.database import engine


def get_db() -> Generator[Session, None, None]:
    """Yield a database session context per request."""
    with Session(engine) as session:
        yield session


def get_tenant_id(x_tenant_id: str = Header(..., alias="X-Tenant-ID")) -> str:
    """Extract and validate the required tenant identifier header."""
    if not x_tenant_id or not x_tenant_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header missing or invalid",
        )
    return x_tenant_id.strip()