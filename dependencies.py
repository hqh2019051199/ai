from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from config import settings

# 初始化app模块数据库引擎
app_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=50,  # 适中大小的连接池
    max_overflow=20,  # 适中的溢出连接数
    pool_timeout=30,
    pool_recycle=3600,
    pool_pre_ping=True,
    pool_use_lifo=True,
    isolation_level="READ COMMITTED"
)

# 创建app模块的会话工厂
AppAsyncSessionLocal = sessionmaker(
    app_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)


# 定义app模块的get_db依赖项
async def get_app_db() -> AsyncSession:
    """
    获取app模块数据库会话的依赖项。
    """
    async with AppAsyncSessionLocal() as session:
        try:
            session.sync_session.expire_on_commit = False
            session.sync_session.autoflush = False
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
