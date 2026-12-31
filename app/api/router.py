from fastapi import APIRouter

from app.api import accounts, dashboard, interviews

router = APIRouter(prefix="/api/v1")
router.include_router(accounts.router)
router.include_router(interviews.router)
router.include_router(dashboard.router)
