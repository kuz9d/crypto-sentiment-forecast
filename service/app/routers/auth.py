from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app import crud
from app.config import settings
from app.deps import CurrentUser, DbSession
from app.schemas import Token, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/token", response_model=Token, summary="Получить JWT по логину и паролю")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    user = crud.get_user_by_username(db, form.username)
    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(
        access_token=create_access_token(user.id),
        expires_in=settings.jwt_expire_minutes * 60,
    )


@router.get("/me", response_model=UserOut, summary="Кто вошел по этому токену")
def me(user: CurrentUser):
    return user
