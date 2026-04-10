from fastapi import APIRouter

from harborline.api.v1 import (
    auth,
    datasets,
    decisions,
    executive,
    forecasts,
    governance,
    initiatives,
    models,
    monitoring,
    scenarios,
    segments,
    settings_router,
    workspaces,
)


def build_router() -> APIRouter:
    router = APIRouter()
    router.include_router(auth.router, prefix="/auth", tags=["auth"])
    router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
    router.include_router(datasets.router, prefix="/workspaces/{workspace_id}/datasets", tags=["datasets"])
    router.include_router(segments.router, prefix="/workspaces/{workspace_id}/segments", tags=["segments"])
    router.include_router(forecasts.router, prefix="/workspaces/{workspace_id}/forecasts", tags=["forecasts"])
    router.include_router(scenarios.router, prefix="/workspaces/{workspace_id}/scenarios", tags=["scenarios"])
    router.include_router(models.router, prefix="/workspaces/{workspace_id}/models", tags=["models"])
    router.include_router(governance.router, prefix="/workspaces/{workspace_id}/governance", tags=["governance"])
    router.include_router(monitoring.router, prefix="/workspaces/{workspace_id}/monitoring", tags=["monitoring"])
    router.include_router(initiatives.router, prefix="/workspaces/{workspace_id}/initiatives", tags=["initiatives"])
    router.include_router(decisions.router, prefix="/workspaces/{workspace_id}/decisions", tags=["decisions"])
    router.include_router(executive.router, prefix="/workspaces/{workspace_id}/executive", tags=["executive"])
    router.include_router(settings_router.router, prefix="/settings", tags=["settings"])
    return router
