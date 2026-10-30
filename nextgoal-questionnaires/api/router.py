from fastapi import APIRouter

from api.athletes import router as athletes_router
from api.consent import router as consent_router
from api.form import router as form_router
from api.health import router as health_router
from api.insights import router as insights_router
from api.provisioning import router as provisioning_router
from api.questionnaires import router as questionnaires_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(athletes_router)
api_router.include_router(insights_router)
api_router.include_router(questionnaires_router)
api_router.include_router(provisioning_router)
api_router.include_router(consent_router)
api_router.include_router(form_router)
