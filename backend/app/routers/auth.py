"""Authentication router — login and user info endpoints."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from app.database import get_pool
from app.models.user import UserLogin, UserCreate, UserResponse, TokenResponse
from app.utils.security import verify_password, hash_password, create_access_token
from app.middleware.auth import get_current_user, require_admin, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(body: UserLogin):
    """Authenticate user and return JWT token."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, username, password_hash, role, tenant, restricted_fields, is_active FROM users WHERE username = $1",
            body.username,
        )

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    if not row["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    if not verify_password(body.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(
        user_id=row["id"],
        username=row["username"],
        role=row["role"],
        tenant=row["tenant"],
        restricted_fields=row["restricted_fields"],
    )

    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=row["id"],
            username=row["username"],
            role=row["role"],
            tenant=row["tenant"],
            restricted_fields=row["restricted_fields"],
            is_active=row["is_active"],
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser = Depends(get_current_user)):
    """Return current authenticated user information."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, username, role, tenant, restricted_fields, is_active, created_at FROM users WHERE id = $1",
            user.user_id,
        )

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse(**dict(row))


@router.get("/users", response_model=list[UserResponse])
async def list_users(user: CurrentUser = Depends(require_admin)):
    """List all users (admin only)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, username, role, tenant, restricted_fields, is_active, created_at FROM users ORDER BY id"
        )

    return [UserResponse(**dict(row)) for row in rows]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(body: UserCreate, user: CurrentUser = Depends(require_admin)):
    """Create a new user (admin only)."""
    pool = await get_pool()
    hashed = hash_password(body.password)

    async with pool.acquire() as conn:
        # Check if username already exists
        existing = await conn.fetchrow(
            "SELECT id FROM users WHERE username = $1", body.username
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists",
            )

        row = await conn.fetchrow(
            """INSERT INTO users (username, password_hash, role, tenant, restricted_fields)
               VALUES ($1, $2, $3, $4, $5)
               RETURNING id, username, role, tenant, restricted_fields, is_active, created_at""",
            body.username,
            hashed,
            body.role,
            body.tenant,
            body.restricted_fields,
        )

    logger.info(f"User created: {body.username} (role={body.role}, tenant={body.tenant})")
    return UserResponse(**dict(row))


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, user: CurrentUser = Depends(require_admin)):
    """Delete a user (admin only)."""
    if user_id == user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete yourself",
        )

    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM users WHERE id = $1", user_id)

    if result == "DELETE 0":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
