"""
Dependency для FastAPI: получить текущего пользователя по JWT-токену
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.auth.security import decode_access_token
from app.database import get_db
from app.models import User


#tokenUrl
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    creds_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Невалидный или истёкший токен",
        headers={"WWW-Authenticate": "Bearer"},
    )

    #Декодировать токен
    try:
        user_id = decode_access_token(token)
    except jwt.PyJWTError:
        raise creds_exc

    #Ищем пользователя в БД
    user = db.get(User, user_id)
    if user is None:
        raise creds_exc

    return user
