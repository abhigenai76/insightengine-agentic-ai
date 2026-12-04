from fastapi import APIRouter

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.decisions import router as decisions_router
from app.api.routes.health import router as health_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.recommendations import router as recommendations_router
from app.api.routes.reports import router as reports_router
from app.api.routes.simulations import router as simulations_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(knowledge_router)
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(decisions_router)
api_router.include_router(simulations_router)
api_router.include_router(recommendations_router)
api_router.include_router(reports_router)
