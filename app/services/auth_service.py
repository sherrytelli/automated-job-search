from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    BadRequestException,
    UnauthorizedException,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repo import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)
        self.session = session

    async def register(self, email: str, password: str) -> dict:
        existing = await self.user_repo.get_by_email(email)
        if existing:
            raise BadRequestException("Email already registered")

        user = await self.user_repo.create(
            email=email, hashed_password=hash_password(password)
        )

        access = create_access_token(str(user.id))
        refresh = create_refresh_token(str(user.id))

        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
        }

    async def login(self, email: str, password: str) -> dict:
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedException("Invalid email or password")

        access = create_access_token(str(user.id))
        refresh = create_refresh_token(str(user.id))

        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload is None:
            raise UnauthorizedException("Invalid or expired refresh token")
        if payload.get("type") != "refresh":
            raise UnauthorizedException("Token is not a refresh token")

        user_id = payload.get("sub")
        if not user_id:
            raise UnauthorizedException("Invalid token payload")

        user = await self.user_repo.get_by_id(int(user_id))
        if not user:
            raise UnauthorizedException("User not found")

        access = create_access_token(str(user.id))
        new_refresh = create_refresh_token(str(user.id))

        return {
            "access_token": access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }
