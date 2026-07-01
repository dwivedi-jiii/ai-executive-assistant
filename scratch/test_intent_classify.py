import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.conversational import ConversationalAgent

def check_intent():
    agent = ConversationalAgent()
    message = "i want the first otp i got from erpkgp@adm.iitkgp.ac.in"
    print(f"Testing Message: '{message}'")
    intent = agent.classify_intent(message)
    print("\nLLaMA Intent Classification:")
    print(f"  Tool Chosen: {intent.tool}")
    print(f"  Search Query: {intent.search_query}")
    print(f"  Limit: {intent.limit}")

if __name__ == "__main__":
    check_intent()
