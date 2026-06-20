from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from datetime import datetime
import os
from dotenv import load_dotenv
import logging
from bson import ObjectId

load_dotenv()

logger = logging.getLogger(__name__)

# MongoDB connection
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "sas_analyzer")


class Database:
    def __init__(self):
        self.client = None
        self.db = None
        self.connect()

    def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = MongoClient(
                MONGODB_URI,
                serverSelectionTimeoutMS=10000,
                socketTimeoutMS=20000,
                connectTimeoutMS=10000,
            )
            self.db = self.client[DB_NAME]
            self.client.admin.command("ping")
            logger.info(f"✅ Connected to MongoDB: {DB_NAME}")

            self.db.users.create_index("email", unique=True)
            self.db.users.create_index("role")
            self.db.users.create_index("status")
            self.db.users.create_index("is_approved")
            self.db.analyses.create_index("user_id")
            self.db.analyses.create_index("created_at")

        except ConnectionFailure as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            raise

    def create_user(
        self,
        email: str,
        password_hash: str,
        username: str,
        sas_config: dict = None,
        role: str = "user",
    ):
        """Create a new user. status=pending until admin approves (admin role → approved)."""
        email = (email or "").strip().lower()
        approved = role == "admin"
        doc_status = "approved" if approved else "pending"
        user = {
            "email": email,
            "password_hash": password_hash,
            "username": username,
            "sas_config": sas_config or {},
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "is_active": True,
            "role": role,
            "status": doc_status,
            "is_approved": approved,
        }

        result = self.db.users.insert_one(user)
        logger.info("User created: %s status=%s", email, doc_status)
        return result.inserted_id

    def get_user_by_email(self, email: str):
        normalized = (email or "").strip().lower()
        return self.db.users.find_one({"email": normalized})

    def approve_user(self, user_id: str):
        result = self.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "is_approved": True,
                    "status": "approved",
                    "is_active": True,
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        return result.modified_count > 0

    def approve_user_by_email(self, email: str):
        email = (email or "").strip().lower()
        result = self.db.users.update_one(
            {"email": email},
            {
                "$set": {
                    "is_approved": True,
                    "status": "approved",
                    "is_active": True,
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        return result.modified_count > 0

    def get_user_by_id(self, user_id: str):
        try:
            return self.db.users.find_one({"_id": ObjectId(user_id)})
        except Exception:
            return None

    def update_sas_config(self, user_id: str, sas_config: dict):
        sanitized = {
            "sas_user": sas_config.get("sas_user", ""),
            "sas_password": sas_config.get("sas_password", ""),
            "sas_server": sas_config.get("sas_server", ""),
        }
        result = self.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"sas_config": sanitized, "updated_at": datetime.utcnow()}},
        )
        return result.modified_count > 0

    def save_analysis(self, user_id: str, code: str, analysis: str, metadata: dict = None):
        analysis_doc = {
            "user_id": ObjectId(user_id),
            "code": code,
            "analysis": analysis,
            "code_length": len(code),
            "code_lines": code.count("\n") + 1,
            "metadata": metadata or {},
            "created_at": datetime.utcnow(),
        }

        result = self.db.analyses.insert_one(analysis_doc)
        self._cleanup_old_analyses(user_id)
        return result.inserted_id

    def get_user_analyses(self, user_id: str, limit: int = 10):
        cursor = self.db.analyses.find({"user_id": ObjectId(user_id)}).sort(
            "created_at", -1
        ).limit(limit)
        return list(cursor)

    def get_latest_analysis(self, user_id: str):
        return self.db.analyses.find_one(
            {"user_id": ObjectId(user_id)}, sort=[("created_at", -1)]
        )

    def _cleanup_old_analyses(self, user_id: str, keep: int = 50):
        count = self.db.analyses.count_documents({"user_id": ObjectId(user_id)})
        if count > keep:
            old_analyses = list(
                self.db.analyses.find(
                    {"user_id": ObjectId(user_id)}, {"_id": 1}
                ).sort("created_at", 1).limit(count - keep)
            )
            old_ids = [a["_id"] for a in old_analyses]
            self.db.analyses.delete_many({"_id": {"$in": old_ids}})
            logger.info(f"Cleaned up {len(old_ids)} old analyses")

    def reject_user_by_email(self, email: str):
        email = (email or "").strip().lower()
        result = self.db.users.update_one(
            {"email": email},
            {
                "$set": {
                    "is_approved": False,
                    "status": "pending",
                    "is_active": False,
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        return result.modified_count > 0

    def set_user_approval_status(self, email: str, is_approved: bool):
        email = (email or "").strip().lower()
        update = {
            "is_approved": is_approved,
            "status": "approved" if is_approved else "pending",
            "updated_at": datetime.utcnow(),
        }
        if not is_approved:
            update["is_active"] = False
        else:
            update["is_active"] = True
        result = self.db.users.update_one({"email": email}, {"$set": update})
        return result.modified_count > 0

    def delete_user(self, email: str):
        user = self.get_user_by_email(email)
        if not user:
            return False
        self.db.analyses.delete_many({"user_id": user["_id"]})
        result = self.db.users.delete_one({"_id": user["_id"]})
        return result.deleted_count > 0


db = Database()
