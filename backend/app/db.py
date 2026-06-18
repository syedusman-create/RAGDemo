import os
from dotenv import load_dotenv
from supabase import create_client, Client
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import settings

# Ensure environment variables are loaded
load_dotenv()

# Load credentials from config settings or fallback directly to environment variables
SUPABASE_URL = settings.SUPABASE_URL or os.getenv("SUPABASE_URL")
SUPABASE_KEY = settings.SUPABASE_KEY or os.getenv("SUPABASE_KEY")
DATABASE_URL = settings.DATABASE_URL or os.getenv("DATABASE_URL")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables.")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL must be set in environment variables.")

# Convert standard postgresql:// schema to postgresql+asyncpg:// for async compatibility
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

# Create SQLAlchemy async engine
engine = create_async_engine(DATABASE_URL, echo=True)

# Create async session maker
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Initialize Supabase client
supabase_client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Async generator for database sessions
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
