from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.security import hash_password, verify_password
from app.crud import user as crud_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import PasswordChange, UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Получить текущего пользователя",
    description="Возвращает профиль пользователя, которому принадлежит JWT-токен.",
    responses={401: {"description": "Токен невалиден или истек"}},
)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Обновить профиль",
    description="Позволяет изменить username или email текущего пользователя. "
    "Передаются только те поля, которые нужно изменить.",
    responses={
        400: {"description": "Пользователь с таким email уже существует"},
        401: {"description": "Токен невалиден или истек"},
    },
)
async def update_user_me(
    user_in: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    if user_in.email is not None:
        normalized_email = crud_user.normalize_email(user_in.email)
        if normalized_email != current_user.email:
            existing_user = await crud_user.get_user_by_email(db, email=normalized_email)
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Пользователь с таким email уже существует",
                )
    updated_user = await crud_user.update_user(
        db, db_user=current_user, user_in=user_in
    )
    return updated_user


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Сменить пароль",
    description="Требует старый пароль для подтверждения. Новый пароль хешируется bcrypt. "
    "Старые JWT-токены остаются валидными до истечения срока.",
    responses={
        400: {"description": "Неверный старый пароль"},
        401: {"description": "Токен невалиден или истек"},
    },
)
async def change_password(
    passwords: PasswordChange,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(passwords.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Неверный старый пароль"
        )
    current_user.hashed_password = hash_password(passwords.new_password)
    db.add(current_user)
    await db.commit()
