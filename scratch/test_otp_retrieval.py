import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.session import SessionLocal
from app.agents.conversational import ConversationalAgent
from app.schemas.chat import IntentResult

def test_retrieval():
    db = SessionLocal()
    agent = ConversationalAgent()
    
    intent = IntentResult(
        tool="search_keyword",
        search_query="otp from erpkgp@adm.iitkgp.ac.in",
        limit=1,
        sort_order="asc"
    )
    
    print("Simulating Search Retrieval...")
    emails = agent.execute_retrieval(db, intent)
    
    if not emails:
        print("[FAIL] No matching emails found in database!")
    else:
        print(f"[SUCCESS] Found {len(emails)} email:")
        for idx, email in enumerate(emails):
            # Clean string function to strip non-ascii characters for console print safety
            safe_subject = email.subject.encode('ascii', 'ignore').decode('ascii')
            safe_body = email.body[:120].encode('ascii', 'ignore').decode('ascii').strip()
            
            print(f"\n[{idx+1}] ID: {email.id}")
            print(f"    Sender: {email.sender}")
            print(f"    Subject: {safe_subject}")
            print(f"    Body: {safe_body}...")
            print(f"    Received At: {email.received_at}")

    db.close()

if __name__ == "__main__":
    test_retrieval()
