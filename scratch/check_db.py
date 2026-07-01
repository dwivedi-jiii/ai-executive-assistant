import sys
import os
from sqlalchemy import create_engine, inspect, text

# Add the project root to the python import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.database.session import SessionLocal
from app.repositories.email import EmailRepository
from app.agents.analyzer import EmailAnalyzerAgent

def safe_str(text_val: str) -> str:
    """
    Encodes string using terminal active encoding, discarding unrenderable characters
    (like emojis) to prevent Windows encoding errors on prints.
    """
    if not text_val:
        return ""
    encoding = sys.stdout.encoding or "utf-8"
    return text_val.encode(encoding, errors="ignore").decode(encoding)


def inspect_and_backfill():
    print("Database URL:", settings.DATABASE_URL.replace(settings.POSTGRES_PASSWORD, "****"))
    engine = create_engine(settings.DATABASE_URL)

    
    # 1. Check database counts
    with engine.connect() as conn:
        total_count = conn.execute(text("SELECT COUNT(*) FROM emails;")).scalar()
        processed_count = conn.execute(text("SELECT COUNT(*) FROM emails WHERE priority IS NOT NULL;")).scalar()
        print(f"\nTotal emails in database: {total_count}")
        print(f"Emails prioritized (1-3): {processed_count}")
        
        if processed_count > 0:
            sample_processed = conn.execute(
                text("SELECT id, sender, subject, category, summary, priority FROM emails WHERE priority IS NOT NULL LIMIT 1;")
            ).fetchone()
            print(f"\n[SAMPLE ANALYZED & PRIORITIZED EMAIL]:\n"
                  f"  ID: {sample_processed[0]}\n"
                  f"  Sender: {safe_str(sample_processed[1])}\n"
                  f"  Subject: {safe_str(sample_processed[2])}\n"
                  f"  Category: {safe_str(sample_processed[3])}\n"
                  f"  Summary: {safe_str(sample_processed[4])}\n"
                  f"  Priority Rating: {sample_processed[5]}")
            
    # 2. If there are unprioritized emails, run retroactive analysis on them now
    unprioritized_count = total_count - processed_count
    if unprioritized_count > 0:
        print(f"\nFound {unprioritized_count} unprioritized emails in database.")
        print("Running retroactive priority calculation on them now...")
        
        db = SessionLocal()
        try:
            from app.models.email import Email
            unprocessed_emails = db.query(Email).filter(Email.priority == None).all()
            analyzer = EmailAnalyzerAgent()
            
            for index, email in enumerate(unprocessed_emails):
                print(f"({index + 1}/{unprioritized_count}) Analyzing & Prioritizing: {safe_str(email.subject[:40])}...")
                analysis = analyzer.analyze_email(
                    sender=email.sender,
                    subject=email.subject,
                    body=email.body or email.snippet or ""
                )
                email.category = analysis.category
                email.summary = analysis.summary
                email.processed = True
                
                # Apply priority engine calculation
                from app.services.priority import PriorityEngine
                priority_val, priority_reason = PriorityEngine.calculate_priority(
                    subject=email.subject,
                    sender=email.sender,
                    analysis=analysis
                )
                email.priority = priority_val
                
                db.add(email)
                db.commit()  # Save changes step-by-step
                
            print("\nRetroactive prioritization complete! All database rows are now prioritized.")
        except Exception as e:
            print(f"Error running retroactive analysis: {str(e)}")
        finally:
            db.close()

if __name__ == "__main__":
    inspect_and_backfill()
