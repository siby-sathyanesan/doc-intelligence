from fastapi import APIRouter

from app.modules.documents.routes.v1.router import router as documents_router
from app.modules.organisations.routes.v1.router import (
    join_requests_router,
    organisations_router,
    tags_router,
)
from app.modules.users.routes.v1.router import router as auth_router

router = APIRouter(prefix="/api/v1")
router.include_router(auth_router)
router.include_router(organisations_router)
router.include_router(join_requests_router)
router.include_router(tags_router)
router.include_router(documents_router)
