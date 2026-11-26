"""Точка входа REST API: uvicorn server.main:app --reload."""
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .repository import RepositoryError, get_repository
from .routers import auth, dictionaries, imports, listings, moderation, promotion, reports

settings = get_settings()

app = FastAPI(
    title="Доска объявлений API",
    version="1.0.0",
    description="REST API учебного приложения «Доска объявлений» (УП.01, вариант 20)",
)

origins = [origin.strip() for origin in settings.cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RepositoryError)
async def repository_error_handler(request: Request, exc: RepositoryError):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


@app.get("/health")
def health():
    return {"status": "ok", "service": "ads-api"}


@app.get("/api/repository-info")
def repository_info(repo=Depends(get_repository)):
    return {"repository": type(repo).__name__}


app.include_router(auth.router)
app.include_router(listings.router)
app.include_router(dictionaries.router)
app.include_router(moderation.router)
app.include_router(promotion.router)
app.include_router(imports.router)
app.include_router(reports.router)

# Сайт раздаётся тем же сервером: запросы к API идут по тому же адресу,
# поэтому CORS нужен только при отдельном запуске статического сервера.
web_dir = Path(__file__).resolve().parent.parent / "web"
if web_dir.is_dir():
    app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
