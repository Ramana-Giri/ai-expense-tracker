from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument

from app.config import get_settings

settings = get_settings()
client = MongoClient(
    settings.mongodb_uri,
    serverSelectionTimeoutMS=10000,
    connectTimeoutMS=10000,
    socketTimeoutMS=20000,
    appname="AIExpenseTracker",
)
database = client[settings.mongodb_database]


def get_db():
    return database


def ensure_indexes():
    database.users.create_index([("email", ASCENDING)], unique=True, name="uq_users_email")
    database.transactions.create_index(
        [("user_id", ASCENDING), ("transaction_date", DESCENDING)],
        name="ix_transactions_user_date",
    )
    database.transactions.create_index(
        [("user_id", ASCENDING), ("fingerprint", ASCENDING)],
        unique=True,
        partialFilterExpression={"fingerprint": {"$exists": True}},
        name="uq_transactions_user_fingerprint",
    )
    database.categories.create_index(
        [("user_id", ASCENDING), ("name", ASCENDING), ("transaction_type", ASCENDING)],
        unique=True,
        name="uq_categories_user_name_type",
    )
    database.budgets.create_index(
        [("user_id", ASCENDING), ("month", ASCENDING), ("category_id", ASCENDING)],
        unique=True,
        name="uq_budgets_user_month_category",
    )
    database.payment_methods.create_index(
        [("user_id", ASCENDING), ("name", ASCENDING)],
        unique=True,
        name="uq_payment_methods_user_name",
    )
    database.agent_tool_calls.create_index(
        [("created_at", DESCENDING)], name="ix_agent_calls_created"
    )
    database.agent_runs.create_index(
        [("created_at", DESCENDING)], name="ix_agent_runs_created"
    )
    database.agent_runs.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="ix_agent_runs_user_created",
    )
    database.agent_tool_calls.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="ix_agent_calls_user_created",
    )
    database.statement_jobs.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="ix_statement_jobs_user_created",
    )


def next_id(collection_name: str) -> int:
    result = database.counters.find_one_and_update(
        {"_id": collection_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(result["seq"])


def ping_database():
    return database.command("ping")
