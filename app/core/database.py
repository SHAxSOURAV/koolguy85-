import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings

logger = logging.getLogger("database")

class Database:
    client: AsyncIOMotorClient = None
    db: AsyncIOMotorDatabase = None

db_instance = Database()

async def connect_to_mongo():
    logger.info(f"Connecting to MongoDB database '{settings.MONGO_DB_NAME}'...")
    db_instance.client = AsyncIOMotorClient(settings.MONGO_URL, tz_aware=True)
    db_instance.db = db_instance.client[settings.MONGO_DB_NAME]

    # Create unique indexes
    users_col = db_instance.db["users"]
    await users_col.create_index("email", unique=True)

    tokens_col = db_instance.db["token_blacklist"]
    await tokens_col.create_index("token", unique=True)

    logger.info("Connected to MongoDB successfully and indexes created.")

async def close_mongo_connection():
    if db_instance.client:
        logger.info("Closing MongoDB connection...")
        db_instance.client.close()
        logger.info("MongoDB connection closed.")

def get_db() -> AsyncIOMotorDatabase:
    if db_instance.db is None:
        # Fallback synchronous client setup if needed
        client = AsyncIOMotorClient(settings.MONGO_URL, tz_aware=True)
        return client[settings.MONGO_DB_NAME]
    return db_instance.db
