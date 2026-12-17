
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.outcome import router as outcome_router
from app.config import settings
from app.routes.health import router as health_router
from app.routes.incidents import router as incidents_router
from app.routes.review import router as review_router
from app.routes.fix_actions import router as fix_actions_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(incidents_router)
app.include_router(review_router)
app.include_router(outcome_router)
app.include_router(fix_actions_router)

@app.get("/")
def root():
    return {
        "app": "Precedent",
        "message": "Your AI Architecture Guardian is running!",
    }
