from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import User
from app.predictor import Predictor, get_predictor
from app.security import read_user_id

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    # если заголовка Authorization нет, oauth2_scheme сам ответит 401
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Токен неверный или просрочен",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = read_user_id(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized from None

    user = crud.get_user(db, user_id)
    if user is None:
        raise unauthorized
    return user


# короткие имена, чтобы не повторять Depends в каждом маршруте
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
ModelDep = Annotated[Predictor, Depends(get_predictor)]
