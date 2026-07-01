import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.session import SessionLocal
from app.agents.conversational import ConversationalAgent

def test_specific_otp_query():
    db = SessionLocal()
    agent = ConversationalAgent()
    message = "did i receive any otp that is not from erp@adm.iitkgp.ac.in"
    
    print(f"Testing User Message: '{message}'")
    
    # 1. Intent Classification
    intent = agent.classify_intent(message)
    print("\n[1] LLaMA Classified Intent:")
    print(f"    Tool: {intent.tool}")
    print(f"    Search Query: {intent.search_query}")
    print(f"    Limit: {intent.limit}")
    print(f"    Sort Order: {intent.sort_order}")
    
    # 2. Database Retrieval
    emails = agent.execute_retrieval(db, intent)
    print(f"\n[2] Database Returned {len(emails)} records:")
    for email in emails:
        # Clean string function to strip non-ascii characters for console print safety
        safe_subject = email.subject.encode('ascii', 'ignore').decode('ascii')
        print(f"    - ID: {email.id} | Subject: {safe_subject[:50]} | Sender: {email.sender}")
        
    # 3. LLaMA Synthesis
    response = agent.generate_response(message, emails)
    print(f"\n[3] LLaMA Generated Response:\n{response}")
    
    db.close()

if __name__ == "__main__":
    test_specific_otp_query()
