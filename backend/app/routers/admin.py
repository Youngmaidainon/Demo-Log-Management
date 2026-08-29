"""Admin router — manage tenants and infrastructure."""

import logging
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from app.database import get_pool
from app.middleware.auth import get_current_user, require_admin, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


class CreateTenantRequest(BaseModel):
    tenant: str = Field(..., min_length=2, max_length=64, pattern="^[a-zA-Z0-9_-]+$")


@router.post("/tenants", status_code=status.HTTP_201_CREATED)
async def provision_tenant(
    req: CreateTenantRequest,
    user: CurrentUser = Depends(require_admin),
):
    """
    Explicitly provision a new tenant schema.
    Requires admin role.
    """
    tenant = req.tenant
    pool = await get_pool()
    try:
        async with pool.acquire() as conn:
            # Check if tenant exists
            existing = await conn.fetchval("SELECT 1 FROM tenants WHERE name = $1", tenant)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Tenant '{tenant}' already exists."
                )
            
            # Create schema and partitions using the existing plpgsql function
            await conn.execute("SELECT create_tenant_schema($1)", tenant)
            
            logger.info(f"Admin {user.username} provisioned new tenant schema: {tenant}")
            return {"status": "success", "tenant": tenant}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to provision tenant {tenant}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to provision tenant infrastructure"
        )
