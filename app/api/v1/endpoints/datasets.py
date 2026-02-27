from fastapi import APIRouter, Depends
from app.api.deps import get_current_user, require_role

router = APIRouter(prefix="/datasets", tags=["datasets"])

@router.get("")
def list_datasets(user: dict = Depends(get_current_user)):
    return {
        "user": user,
        "datasets": ["finance_kpi", "sales_performance"]
    }

@router.get("/admin")
def admin_only(user: dict = Depends(require_role("admin"))):
    return {"message": f"Welcome admin {user['email']}"}