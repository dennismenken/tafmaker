from fastapi import APIRouter
from .projects import router as projects_router
from .tracks import router as tracks_router
from .groups import router as groups_router
from .jobs import router as jobs_router

api_router = APIRouter()

api_router.include_router(projects_router, prefix="/projects", tags=["projects"])
api_router.include_router(tracks_router, prefix="/projects/{project_id}/tracks", tags=["tracks"])
api_router.include_router(groups_router, prefix="/projects/{project_id}/groups", tags=["groups"])
api_router.include_router(jobs_router, prefix="/jobs", tags=["jobs"])

