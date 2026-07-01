from app.schemas.email_analysis import EmailAnalysisResult
from app.services.priority import PriorityEngine


def test_priority_engine_otp_high() -> None:
    """
    Verifies that subjects containing verification codes/OTPs are forced to High Priority (3).
    """
    analysis = EmailAnalysisResult(
        category="Personal",
        summary="A security verification login notification.",
        action_items=[],
        deadlines=[],
        meetings=[],
        suggested_priority=1,  # LLM mistakenly rates it low
        priority_reason="Security verification code notification"
    )

    priority_val, reason = PriorityEngine.calculate_priority(
        subject="Your Sign In OTP code is 987654",
        sender="auth@bank.com",
        analysis=analysis
    )

    assert priority_val == 3
    assert "High priority keyword" in reason


def test_priority_engine_spam_low() -> None:
    """
    Verifies that emails categorized as Spam or Promotions are forced to Low Priority (1).
    """
    analysis = EmailAnalysisResult(
        category="Spam",  # Classified as spam
        summary="Buy cheap stuff now.",
        action_items=[],
        deadlines=[],
        meetings=[],
        suggested_priority=3,  # LLM mistakenly suggests High priority
        priority_reason="Spam offer message"
    )

    priority_val, reason = PriorityEngine.calculate_priority(
        subject="Super cheap deals today!",
        sender="spammer@ad.com",
        analysis=analysis
    )

    assert priority_val == 1
    assert "low-value category" in reason


def test_priority_engine_iitkgp_boost() -> None:
    """
    Verifies that emails sent from academic portal domains are boosted to at least Medium Priority (2).
    """
    analysis = EmailAnalysisResult(
        category="Newsletters",
        summary="Academic newsletter bulletin.",
        action_items=[],
        deadlines=[],
        meetings=[],
        suggested_priority=1,  # LLM suggests low
        priority_reason="Academic bulletin"
    )

    priority_val, reason = PriorityEngine.calculate_priority(
        subject="Weekly Gymkhana bulletin",
        sender="gymkhana@iitkgp.ac.in",
        analysis=analysis
    )

    assert priority_val == 2
    assert "iitkgp.ac.in domain" in reason


def test_priority_engine_llm_suggested() -> None:
    """
    Verifies that the engine defaults to the LLM's suggested rating when no rules trigger.
    """
    from app.schemas.email_analysis import DeadlineTask
    analysis = EmailAnalysisResult(
        category="Work",
        summary="Sync slides before the project call.",
        action_items=["Review slides"],
        deadlines=[
            DeadlineTask(title="Review slides task", due_date="2026-07-02T17:00:00")
        ],
        meetings=[],
        suggested_priority=3,
        priority_reason="Requires review before afternoon meeting"
    )

    priority_val, reason = PriorityEngine.calculate_priority(
        subject="Project slides draft",
        sender="teammate@company.com",
        analysis=analysis
    )

    assert priority_val == 3
    assert reason == "Requires review before afternoon meeting"
