from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.services.gmail import GmailService
from app.repositories.user import UserRepository
from app.core.logger import logger

scheduler = BackgroundScheduler()


def poll_gmail_for_users() -> None:
    """
    Background job function executed by the scheduler.
    Opens a separate DB session, searches for the dev user, and syncs their Gmail inbox.
    """
    logger.info("Executing background Gmail synchronization job...")
    db: Session = SessionLocal()
    try:
        # Resolve the default user
        user = UserRepository.get_by_email(db, "default_user@assistant.local")
        if not user:
            logger.info("Background sync skipped: No default user registered in database yet.")
            return

        # Fetch and sync recent emails (limit to 10 for background check)
        synced = GmailService.sync_inbox(db=db, user_id=user.id, max_results=10)
        logger.info(f"Background Gmail sync completed. Synced {len(synced)} new emails.")
    except Exception as e:
        logger.error(f"Background email sync job failed: {str(e)}")
    finally:
        db.close()


def start_email_scheduler() -> None:
    """
    Starts the background scheduler and registers the Gmail sync job on a 5-minute interval.
    """
    if not scheduler.running:
        # Run every 5 minutes in a production setup; 1 minute for faster developer feedback
        scheduler.add_job(
            poll_gmail_for_users,
            trigger="interval",
            minutes=1,
            id="gmail_sync_job",
            replace_existing=True
        )
        scheduler.start()
        logger.info("Background Email Scheduler started successfully (Polling Interval: 1 minute).")


def shutdown_email_scheduler() -> None:
    """
    Gracefully shuts down the background scheduler during API server shutdown.
    """
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Background Email Scheduler shut down successfully.")
