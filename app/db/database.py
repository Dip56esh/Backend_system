
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from app.core.config import settings
from app.models.db_models import Base


engine = create_async_engine(settings.DATABASE_URL, echo=False)

SessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)


async def get_db():
   
    async with SessionLocal() as session:
        yield session


async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)