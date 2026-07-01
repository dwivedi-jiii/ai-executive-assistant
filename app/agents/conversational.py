from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.logger import logger
from app.llm.factory import get_llm_service
from app.schemas.chat import IntentResult, ChatResponse
from app.models.email import Email


class ConversationalAgent:
    """
    Conversational Agent implementing RAG (Retrieval-Augmented Generation) pipeline:
    1. Classifies user question intent to choose database query.
    2. Retrieves matched email records from PostgreSQL.
    3. Synthesizes context to generate markdown conversational answers.
    """

    def __init__(self) -> None:
        self.llm_service = get_llm_service()

    def classify_intent(self, message: str) -> IntentResult:
        """
        Queries LLM to classify user message intent into structured routing rules.
        """
        system_prompt = (
            "You are a routing agent for an email database assistant.\n\n"
            "Analyze the user's message and select the most appropriate database tool to query emails:\n"
            "1. 'get_high_priority': Selected when the user asks for urgent, high-priority, or critical tasks/emails.\n"
            "2. 'get_recent_emails': Selected when the user asks for latest, recent, or general email list queries.\n"
            "3. 'search_keyword': Selected when the user specifies a keyword search (e.g., 'emails about OTP', 'promotions regarding CAT').\n"
            "4. 'general_qa': Selected when the user is greeting you or asking non-email database questions (e.g. 'hello', 'what is your name?').\n\n"
            "Provide search_query keyword parameters ONLY when selecting 'search_keyword'."
        )

        try:
            return self.llm_service.generate_structured_output(
                prompt=message,
                response_model=IntentResult,
                system_prompt=system_prompt,
                temperature=0.0
            )
        except Exception as e:
            logger.error(f"Failed to classify user intent: {str(e)}")
            # Default to recent retrieval to prevent crash
            return IntentResult(tool="get_recent_emails", limit=5)

    def execute_retrieval(self, db: Session, intent: IntentResult) -> list[Email]:
        """
        Queries PostgreSQL to retrieve relevant emails matching intent classification parameters.
        Supports sorting direction and multi-word tokenized searches on sender, subject, and body.
        """
        from sqlalchemy import and_, or_
        limit = min(intent.limit, 20)  # Bound retrieval size to prevent context overflow

        # Determine sorting direction
        sort_column = Email.received_at.asc() if intent.sort_order == "asc" else Email.received_at.desc()

        try:
            if intent.tool == "get_high_priority":
                return db.query(Email).filter(
                    Email.priority == 3
                ).order_by(sort_column).limit(limit).all()

            elif intent.tool == "search_keyword" and intent.search_query:
                # Tokenize the search query and exclude common stop/filler words
                stopwords = {"from", "about", "want", "the", "got", "get", "emails", "email", "mail", "show", "first", "latest", "recent"}
                words = [w.lower().strip() for w in intent.search_query.split() if w.lower().strip() and w.lower().strip() not in stopwords]
                
                if not words:
                    words = [intent.search_query.lower().strip()]

                conditions = []
                for word in words:
                    term = f"%{word}%"
                    conditions.append(
                        or_(
                            Email.subject.ilike(term),
                            Email.body.ilike(term),
                            Email.sender.ilike(term)
                        )
                    )

                return db.query(Email).filter(
                    and_(*conditions)
                ).order_by(sort_column).limit(limit).all()

            elif intent.tool == "get_recent_emails":
                return db.query(Email).order_by(
                    sort_column
                ).limit(limit).all()

            return []  # General QA doesn't query database directly

        except Exception as e:
            logger.error(f"Database retrieval failed for RAG helper: {str(e)}")
            return []

    def generate_response(self, message: str, emails: list[Email], assistant_name: str = "Assistant") -> str:
        """
        Synthesizes the retrieved database records and generates the final markdown response.
        """
        system_prompt = (
            f"You are {assistant_name}, a helpful, direct, and concise AI co-pilot for Sakshi Simran, "
            "a student at IIT Kharagpur.\n\n"
            "Analyze the retrieved email context provided to draft a clear, conversational response.\n\n"
            "CRITICAL FORMATTING RULES:\n"
            "1. Write in a DIRECT, CONCISE chat style. Talk like a friendly human chat assistant.\n"
            "2. DO NOT use email formatting. Avoid headers like 'Subject:', greetings like 'Dear Sakshi Simran', and signatures like 'Best regards, [Your AI Assistant]'.\n"
            "3. Answer the user's question directly. List matching emails using neat markdown bullets. Include sender and subject.\n"
            "4. If no matching emails are found, politely state that no records match their request."
        )

        # Build context template from retrieved emails
        context_str = "Retrieved Email Records:\n"
        if not emails:
            context_str += "No matching email records found in database.\n"
        else:
            for index, email in enumerate(emails):
                context_str += (
                    f"[{index + 1}] Sender: {email.sender}\n"
                    f"    Subject: {email.subject}\n"
                    f"    Priority: {email.priority} (1=Low, 2=Medium, 3=High)\n"
                    f"    Category: {email.category}\n"
                    f"    Summary: {email.summary or email.snippet}\n"
                    f"    Date: {email.received_at.strftime('%Y-%m-%d %H:%M')}\n\n"
                )

        prompt = (
            f"User Question: '{message}'\n\n"
            f"{context_str}\n\n"
            f"Draft your direct response."
        )

        try:
            return self.llm_service.generate_text(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.2
            )
        except Exception as e:
            logger.error(f"Conversational generation failed: {str(e)}")
            return "I apologize, but I encountered an internal error trying to access LLaMA."
