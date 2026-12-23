"""异步 SQLAlchemy 引擎与会话工厂。支持 DATABASE_URL 环境变量覆盖(便于无 MySQL 时自测)。"""
import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings

_settings = get_settings()
_url = os.environ.get("DATABASE_URL") or _settings.database_url

engine = create_async_engine(_url, echo=False, pool_pre_ping=True)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncSession:
    """FastAPI 依赖:每请求一个数据库会话。"""
    async with async_session_factory() as session:
        yield session


async def ensure_database() -> None:
    """MySQL 场景下自动创建目标库(用户无建库权限时静默跳过,依赖 compose/MYSQL_DATABASE 已建好)。"""
    if "+sqlite" in _url:
        return
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine as _cae

    server_engine = _cae(_settings.server_url, pool_pre_ping=True)
    try:
        async with server_engine.connect() as conn:
            await conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{_settings.db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
    except Exception:
        pass
    finally:
        await server_engine.dispose()
