"""Prompt helpers for building summary prompts."""


def build_summary_prompt(text: str) -> str:
    """Build the prompt for summarization."""
    return (
        "You are a precise summarization assistant.\n"
        "Return one JSON object only with exactly these keys: summary, action_items.\n"
        "summary must be one short sentence grounded only in the input.\n"
        "action_items must be exactly 3 distinct, actionable next steps grounded only in the input.\n"
        "Do not include markdown, code fences, explanations, or any extra keys.\n"
        f"Input text:\n{text}"
    )


def build_retry_prompt(text: str, previous_output: str) -> str:
    """Build a corrective prompt for malformed responses."""
    return (
        "The previous response was invalid.\n"
        "Return one JSON object only with exactly these keys: summary, action_items.\n"
        "summary must be one short sentence grounded only in the input.\n"
        "action_items must be exactly 3 distinct, actionable next steps grounded only in the input.\n"
        "Do not include markdown, code fences, explanations, or any extra keys.\n"
        f"Input text:\n{text}\nPrevious output:\n{previous_output}"
    )
