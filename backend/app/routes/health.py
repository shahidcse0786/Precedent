from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "app": "Precedent",
        "message": "Precedent API is running!",
    }