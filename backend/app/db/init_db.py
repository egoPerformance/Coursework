import asyncio

from app.db.base import Base
from app.db.session import engine
from app.models.user import User


async def init_db():
    print("Создание таблиц...")
    async with engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)
    print("Таблицы готовы к работе!")


if __name__ == "__main__":
    asyncio.run(init_db())
