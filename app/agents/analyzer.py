from datetime import datetime
from app.core.logger import logger
from app.llm.factory import get_llm_service
from app.schemas.email_analysis import EmailAnalysisResult


class EmailAnalyzerAgent:
    """
    Agent responsible for analyzing raw emails.
    Uses LLM service to categorize, summarize, and extract actionable elements.
    """

    def __init__(self) -> None:
        self.llm_service = get_llm_service()

    def analyze_email(self, sender: str, subject: str, body: str) -> EmailAnalysisResult:
        """
        Submits email data to LLaMA and returns structured extraction elements.
        Falls back to a safe default classification if LLM fails.
        """
        current_time_str = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p local time")
        system_prompt = (
            "You are a professional AI Executive Assistant. Your task is to analyze incoming emails "
            "and extract metadata to help organize the user's schedule and tasks.\n\n"
            f"CRITICAL DATE CONTEXT: Today's current date and time is {current_time_str}. "
            "Use this exact date as the reference point to resolve any relative date terms found in the email "
            "(e.g., 'tomorrow', 'next Friday', 'this coming Monday', 'by July 10th').\n\n"
            "Rules:\n"
            "1. Categorize the email into one of: 'Work', 'Personal', 'Promotions', 'Newsletters', 'Social', 'Spam'.\n"
            "2. Extract specific deadlines and meeting requests (interviews, syncs) with absolute clarity. "
            "Convert any extracted deadlines/meeting dates into exact local ISO 8601 formatting as requested by the schema (e.g., 'YYYY-MM-DDTHH:MM:SS'). "
            "DO NOT append 'Z' or any UTC offset to the timestamps. Keep them as raw local timestamps.\n"
            "3. Draft a neutral, professional summary of the message.\n"
            "4. Suggest a priority level: 3 (High) for urgent tasks, school exams, system OTPs, or critical deadlines; "
            "2 (Medium) for regular personal/work communication; 1 (Low) for news lists, social updates, promotions, and spam.\n"
            "5. Provide a clear 1-sentence priority_reason explaining your choice."
        )


        user_content = (
            f"Sender: {sender}\n"
            f"Subject: {subject}\n\n"
            f"Body:\n{body[:3000]}"  # Truncate to 3000 chars to save context window tokens
        )

        try:
            # Query the LLM adapter for a validated schema object
            result = self.llm_service.generate_structured_output(
                prompt=user_content,
                response_model=EmailAnalysisResult,
                system_prompt=system_prompt,
                temperature=0.0  # Force maximum determinism for extraction tasks
            )
            return result
        except Exception as e:
            logger.error(f"Analyzer Agent failed to process email: {str(e)}")
            # Fail-safe default object to prevent background task failure
            return EmailAnalysisResult(
                category="Personal",
                summary="Failed to parse email summary due to an internal system error.",
                action_items=[],
                deadlines=[],
                meetings=[],
                suggested_priority=2,
                priority_reason="Fallback assignment due to an internal system parser failure."
            )

