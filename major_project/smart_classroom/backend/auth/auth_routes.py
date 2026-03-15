"""
Authentication routes: login endpoint.
"""

from fastapi import APIRouter, HTTPException
from backend.models.schemas import LoginRequest, LoginResponse
from backend.auth.auth_utils import verify_password, create_jwt_token
from backend.utils.sqlite_client import get_supabase_client

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate a user with email, password, and role.
    Returns a JWT token on success.
    """
    db = get_supabase_client()
    user = db.get_user_by_email(request.email)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if user["role"] != request.role.value:
        raise HTTPException(status_code=403, detail="Access denied: Invalid role for this account")

    if user["status"] != "active":
        raise HTTPException(status_code=403, detail="Account is disabled. Contact your administrator.")

    token = create_jwt_token(user["id"], user["email"], user["role"])

    return LoginResponse(
        success=True,
        token=token,
        user={
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "status": user["status"],
        },
        message=f"Welcome back, {user['name']}!",
    )
