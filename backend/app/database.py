from pymongo import MongoClient, ASCENDING, DESCENDING, ReturnDocument
from app.config import get_settings

settings = get_settings()
client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=7000, connectTimeoutMS=7000)
database = client[settings.mongodb_database]

def get_db():
    return database

def ensure_indexes():
    database.users.create_index([("email", ASCENDING)], unique=True)
    database.transactions.create_index([("user_id", ASCENDING), ("transaction_date", DESCENDING)])
    database.transactions.create_index([("user_id", ASCENDING), ("fingerprint", ASCENDING)], unique=True, partialFilterExpression={"fingerprint": {"$exists": True}})
    database.categories.create_index([("user_id", ASCENDING), ("name", ASCENDING), ("transaction_type", ASCENDING)], unique=True)
    database.budgets.create_index([("user_id", ASCENDING), ("month", ASCENDING), ("category_id", ASCENDING)], unique=True)
    database.agent_tool_calls.create_index([("created_at", DESCENDING)])
    database.statement_jobs.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

def next_id(collection_name: str) -> int:
    result = database.counters.find_one_and_update(
        {"_id": collection_name}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return int(result["seq"])
