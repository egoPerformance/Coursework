from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True, echo=False)
asyncSessionLocal = async_sessionmaker(
    class_=AsyncSession, expire_on_commit=False, autoflush=False, bind=engine
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with asyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
