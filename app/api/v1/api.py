from fastapi import APIRouter

api_router = APIRouter()

@api_router.get("/info")
def get_info():
    return {"message": "Bunoraa ML Service API V1"}
