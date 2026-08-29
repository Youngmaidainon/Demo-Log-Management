"""JWT authentication middleware and RBAC dependency injection."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from app.utils.security import decode_access_token

# Bearer token extractor
security_scheme = HTTPBearer()


class CurrentUser(BaseModel):
    """Represents the authenticated user extracted from JWT."""
    user_id: int
    username: str
    role: str      # "admin" or "viewer"
    tenant: str    # "*" for admin, specific tenant for viewer
    restricted_fields: list[str] = []


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> CurrentUser:
    """Extract and validate the current user from the JWT bearer token."""
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(
        user_id=int(payload["sub"]),
        username=payload["username"],
        role=payload["role"],
        tenant=payload["tenant"],
        restricted_fields=payload.get("restricted_fields", []),
    )


async def require_admin(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """Dependency that ensures the current user has admin role."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


def get_tenant_filter(user: CurrentUser) -> str | None:
    """
    Returns the tenant filter value for database queries.
    - Admin (tenant='*'): returns None (no filter — see all tenants)
    - Viewer: returns their specific tenant
    """
    if user.role == "admin" and user.tenant == "*":
        return None
    return user.tenant
