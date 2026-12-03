"""MongoDB client management with short timeouts for graceful degradation."""

from __future__ import annotations

import logging
from typing import Any

from pymongo import ASCENDING, DESCENDING, MongoClient

logger = logging.getLogger(__name__)


class MongoManager:
    """Manages MongoDB connection and prediction history collection."""

    def __init__(self, uri: str, db_name: str) -> None:
        self.uri = uri
        self.db_name = db_name
        self.client: MongoClient[dict[str, Any]] | None = None

    def connect(self) -> None:
        """Create MongoClient with short selection timeout so predictions never hang."""
        try:
            self.client = MongoClient(
                self.uri,
                serverSelectionTimeoutMS=1500,
                connectTimeoutMS=1500,
                socketTimeoutMS=2500,
            )
            # Ping to check availability and create indexes if reachable
            self.client.admin.command("ping")
            col = self.get_predictions_collection()
            if col is not None:
                col.create_index([("prediction_id", ASCENDING)], unique=True)
                col.create_index([("created_at", DESCENDING)])
                col.create_index([("model_name", ASCENDING)])
            logger.info("Connected to MongoDB (%s/%s)", self.uri, self.db_name)
        except Exception as exc:
            logger.warning("MongoDB unavailable at startup (predictions still work): %s", exc)
            self.close()

    def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None

    def get_predictions_collection(self) -> Any:
        if self.client is None:
            return None
        return self.client[self.db_name]["predictions"]


mongo_manager: MongoManager | None = None


def get_mongo_manager() -> MongoManager | None:
    return mongo_manager
