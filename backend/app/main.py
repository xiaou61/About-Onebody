from backend.app.api.routes.agents import router as agents_router
from backend.app.api.routes.chat import router as chat_router
from fastapi import FastAPI

from backend.app.api.routes.imports import router as imports_router
from backend.app.api.routes.memories import router as memories_router
from backend.app.api.routes.persona_cores import router as persona_cores_router
from backend.app.api.routes.subjects import router as subjects_router
from backend.app.core.config import get_settings


settings = get_settings()
app = FastAPI(title=settings.app_name)
app.include_router(agents_router)
app.include_router(chat_router)
app.include_router(imports_router)
app.include_router(memories_router)
app.include_router(persona_cores_router)
app.include_router(subjects_router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
