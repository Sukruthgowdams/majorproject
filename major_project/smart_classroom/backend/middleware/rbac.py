"""
Role-Based Access Control middleware.
FastAPI dependencies that extract the current user from the JWT and enforce role constraints.
"""

from fastapi import Depends, HTTPException, Header
from typing import Dict, Any, List
from backend.auth.auth_utils import decode_jwt_token
from backend.utils.sqlite_client import get_supabase_client


def get_current_user(authorization: str = Header(..., description="Bearer <JWT token>")) -> Dict[str, Any]:
    """
    Extract and validate the current user from the Authorization header.
    Raises 401 if the token is missing/invalid/expired, or if the user account is disabled.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    token = authorization.split(" ", 1)[1]
    payload = decode_jwt_token(token)

    if payload is None:
        raise HTTPException(status_code=401, detail="Token is invalid or expired")

    db = get_supabase_client()
    user = db.get_user_by_id(payload["sub"])

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    if user["status"] != "active":
        raise HTTPException(status_code=403, detail="Account is disabled")

    return user


class RoleChecker:
    """
    Dependency that ensures the current user has one of the allowed roles.
    Usage:  current_user: dict = Depends(RoleChecker(["admin"]))
    """

    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if current_user["role"] not in self.allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied: {current_user['role']} role cannot access this resource",
            )
        return current_user


require_student = RoleChecker(["student"])
require_teacher = RoleChecker(["teacher"])
require_admin = RoleChecker(["admin"])
