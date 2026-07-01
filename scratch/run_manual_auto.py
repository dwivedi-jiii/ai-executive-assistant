import sys
import os
from sqlalchemy import text

# Add the project root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.session import SessionLocal
from app.models.email import Email
from app.agents.analyzer import EmailAnalyzerAgent
from app.services.automation import AutomationService

def test_single_email_automation():
    db = SessionLocal()
    try:
        # Load email ID 37 from the database
        email = db.query(Email).filter(Email.id == 37).first()
        if not email:
            print("Email ID 37 not found in database.")
            return

        print(f"Loaded Email:\n  Sender: {email.sender}\n  Subject: {email.subject}\n  Body: {email.body}\n")

        # 1. Run the AI Analyzer to extract meetings and deadlines
        print("Running AI Analyzer...")
        analyzer = EmailAnalyzerAgent()
        analysis = analyzer.analyze_email(
            sender=email.sender,
            subject=email.subject,
            body=email.body or ""
        )
        
        print("\nAI Extraction Results:")
        print(f"  Category: {analysis.category}")
        print(f"  Summary: {analysis.summary}")
        print(f"  Suggested Priority: {analysis.suggested_priority}")
        print(f"  Priority Reason: {analysis.priority_reason}")
        print(f"  Meetings: {analysis.meetings}")
        print(f"  Deadlines: {analysis.deadlines}")
        print(f"  Action Items: {analysis.action_items}")

        # 2. Trigger the Automation orchestrator manually
        print("\nTriggering Automation Orchestrator...")
        AutomationService.process_email_actions(
            db=db,
            user_id=email.user_id,
            email=email,
            analysis=analysis
        )
        print("\nOrchestrator run completed.")

    except Exception as e:
        import traceback
        print(f"\nFailed to run automation test: {str(e)}")
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_single_email_automation()
