from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_token, verify_password
from app.crud import user as crud_user
from app.db.session import get_db
from app.schemas.token import Token
from app.schemas.user import UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация нового пользователя",
    description="Создает пользователя с уникальным email. Пароль хешируется bcrypt. "
    "Возвращает данные пользователя без пароля.",
    responses={
        400: {"description": "Пользователь с таким email уже существует"},
    },
)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    user = await crud_user.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует",
        )
    new_user = await crud_user.create_user(db, user_in=user_in)
    return new_user


@router.post(
    "/login",
    response_model=Token,
    summary="Вход в систему",
    description="Принимает email (в поле username) и пароль. Проверяет хеш пароля "
    "и выдает JWT-токен сроком действия 30 минут.",
    responses={
        401: {"description": "Неверный email или пароль"},
        403: {"description": "Пользователь неактивен"},
    },
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)
):
    user = await crud_user.get_user_by_email(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь неактивен",
        )
    access_token = create_token(user_id=user.id, email=user.email)
    return {"access_token": access_token, "token_type": "bearer"}
