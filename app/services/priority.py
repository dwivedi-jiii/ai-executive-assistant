from app.schemas.email_analysis import EmailAnalysisResult


class PriorityEngine:
    """
    Priority classification engine that implements a hybrid priority strategy:
    1. Checks deterministic rules (e.g., OTP subjects are high, Spam categories are low).
    2. Adopts semantic LLM suggestions if no rules override.
    """

    @classmethod
    def calculate_priority(cls, subject: str, sender: str, analysis: EmailAnalysisResult) -> tuple[int, str]:
        """
        Computes the final integer priority (1-3) and explanation reason for an email.
        """
        subj_lower = subject.lower()
        sender_lower = sender.lower()

        # Rule 1: High Priority deterministic overrides (Security / Verification Codes)
        high_priority_keywords = [
            "otp", 
            "verification code", 
            "verification link", 
            "security alert", 
            "password reset", 
            "confirm sign in"
        ]
        for keyword in high_priority_keywords:
            if keyword in subj_lower:
                return 3, f"Deterministic rule matched: High priority keyword '{keyword}' found in subject."

        # Rule 2: Low Priority deterministic overrides (Promotions / Spam)
        low_priority_categories = ["spam", "promotions"]
        if analysis.category.lower() in low_priority_categories:
            return 1, f"Deterministic rule matched: Email belongs to low-value category '{analysis.category}'."

        # Rule 3: Direct Academic / Institute Portal Priority Boost
        # Since Sakshi Simran is a student at IIT Kharagpur, portal notifications are highly important
        if "iitkgp.ac.in" in sender_lower or "kgpian" in sender_lower:
            # Boost to at least Medium (2), or preserve High (3) if LLM suggested it
            final_p = max(2, analysis.suggested_priority)
            reason = analysis.priority_reason
            if final_p == 2 and analysis.suggested_priority < 2:
                reason = "Boosted priority to Medium (2) because sender is from the iitkgp.ac.in domain."
            return final_p, reason

        # Rule 4: Fallback to LLM suggested rating if no rules matched
        suggested = analysis.suggested_priority
        # Boundary validation: Enforce rating must fall inside 1 to 3
        if suggested not in [1, 2, 3]:
            return 2, "Defaulted to Medium (2) because LLM suggested priority was out of bounds."

        return suggested, analysis.priority_reason
