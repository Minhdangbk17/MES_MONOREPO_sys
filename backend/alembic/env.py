# alembic/env.py
import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

# --- IMPORT CORE ---
from app.core.database import Base
from app.core.config import settings

# --- IMPORT MODELS (BẮT BUỘC ĐỂ AUTOGENERATE HOẠT ĐỘNG ĐÚNG) ---
# Import module users
from app.modules.users.models import User, Role, Permission, AuditLog, UserPreference

# BẮT BUỘC: Import module auth để tạo bảng refresh_tokens
# Loại bỏ try/except để đảm bảo Alembic không bỏ qua model này nếu có lỗi import
from app.modules.auth.models import RefreshToken
from app.modules.production_design.models import ProductionDesign, WarpYarn, WeftYarn, WarpSetup, WarpSizing, ReedHeddle, RawFabric, FinishedFabric
# QUAN TRỌNG: Bạn cần import tất cả các model nghiệp vụ khác ở đây. 
# Nếu không, Alembic sẽ tạo lệnh DROP TABLE cho các bảng này.
try:
    # Ví dụ: from app.modules.production.models import ProductionOrder, Fabric
    pass 
except ImportError:
    pass

# Đối tượng config của Alembic
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Gán URL động từ settings
config.set_main_option("sqlalchemy.url", str(settings.DATABASE_URL))

def do_run_migrations(connection):
    context.configure(
        connection=connection, 
        target_metadata=target_metadata,
        # Đảm bảo nhận diện đúng các thay đổi kiểu dữ liệu và bảng
        compare_type=True,
        # Tránh lỗi khi làm việc với SQLite (nếu có dùng test)
        render_as_batch=True if "sqlite" in str(settings.DATABASE_URL) else False
    )

    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = str(settings.DATABASE_URL)
    
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()

if context.is_offline_mode():
    context.configure(
        url=str(settings.DATABASE_URL),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
else:
    asyncio.run(run_migrations_online())