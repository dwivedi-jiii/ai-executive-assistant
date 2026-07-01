import os
import json
from app.core.logger import logger

NOTIFICATIONS_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "notifications.json"))


class NotificationService:
    """
    Manages unread counts for automated Google Calendar events and Google Tasks.
    Persists state in a simple data file.
    """

    @classmethod
    def _load_data(cls) -> dict:
        """Loads notifications data from file."""
        if not os.path.exists(NOTIFICATIONS_FILE):
            # Ensure parent directories exist
            os.makedirs(os.path.dirname(NOTIFICATIONS_FILE), exist_ok=True)
            default_data = {"unread_calendar": 0, "unread_tasks": 0}
            cls._save_data(default_data)
            return default_data

        try:
            with open(NOTIFICATIONS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read notifications file: {str(e)}")
            return {"unread_calendar": 0, "unread_tasks": 0}

    @classmethod
    def _save_data(cls, data: dict) -> None:
        """Saves notifications data to file."""
        try:
            os.makedirs(os.path.dirname(NOTIFICATIONS_FILE), exist_ok=True)
            with open(NOTIFICATIONS_FILE, "w") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to write notifications file: {str(e)}")

    @classmethod
    def increment_unread_calendar(cls) -> None:
        """Increments unread Google Calendar event notification count by 1."""
        data = cls._load_data()
        data["unread_calendar"] = data.get("unread_calendar", 0) + 1
        cls._save_data(data)
        logger.info(f"Incremented unread calendar notifications. Count is now: {data['unread_calendar']}")

    @classmethod
    def increment_unread_tasks(cls) -> None:
        """Increments unread Google Tasks notification count by 1."""
        data = cls._load_data()
        data["unread_tasks"] = data.get("unread_tasks", 0) + 1
        cls._save_data(data)
        logger.info(f"Incremented unread tasks notifications. Count is now: {data['unread_tasks']}")

    @classmethod
    def get_unread_counts(cls) -> dict:
        """Returns the current unread notifications dictionary."""
        return cls._load_data()

    @classmethod
    def reset_unread_calendar(cls) -> None:
        """Resets the unread calendar notification count to 0."""
        data = cls._load_data()
        data["unread_calendar"] = 0
        cls._save_data(data)
        logger.info("Reset unread calendar notification count.")

    @classmethod
    def reset_unread_tasks(cls) -> None:
        """Resets the unread tasks notification count to 0."""
        data = cls._load_data()
        data["unread_tasks"] = 0
        cls._save_data(data)
        logger.info("Reset unread tasks notification count.")
