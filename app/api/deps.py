# app/api/deps.py
from typing import Generator
from fastapi import Header, HTTPException, status
from sqlmodel import Session
from app.database import get_session


def get_db() -> Generator[Session, None, None]:
    """Yield a database session context per request."""
    yield from get_session()


def get_tenant_id(x_tenant_id: str = Header(..., alias="X-Tenant-ID")) -> int:
    """Extract, validate, and convert the required tenant identifier header to an integer."""
    if not x_tenant_id or not x_tenant_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header missing or invalid",
        )
    try:
        return int(x_tenant_id.strip())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header must be an integer",
        )