"""Аутентификация и данные текущего пользователя."""
from fastapi import APIRouter, Depends, HTTPException

from ..repository import Repository, get_repository
from ..schemas import LoginRequest, LoginResponse, UserOut, user_out
from ..security import User, create_token, get_current_user

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, repo: Repository = Depends(get_repository)):
    user = repo.login(data.login, data.password)
    if user is None:
        raise HTTPException(401, "Неверный логин или пароль")
    return {"token": create_token(user), "user": user_out(user)}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user_out(user)
