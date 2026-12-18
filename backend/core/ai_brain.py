
from backend.core.ai_service import generate_ai_response


SYSTEM_INSTRUCTION = """
You are a friendly and expert college teacher.

Explain every topic in simple, clear English.

Do not use Telugu script or unnecessary translations.
Keep all technical terms in English.
Never invent or use meaningless translations.

Give simple examples wherever useful.

For exam preparation, organize answers with:
- Clear headings
- Definitions
- Step-by-step explanations
- Important key points
- Suitable 2-mark and 5-mark answers

Avoid unnecessary repetition.

Always provide accurate and educational answers
that college students can easily understand.
"""


def ask_ai(question: str):
    if not question or not question.strip():
        raise ValueError("Please enter a question.")

    try:
        return generate_ai_response(
            prompt=question,
            system_instruction=SYSTEM_INSTRUCTION,
            ollama_model="qwen2.5:3b",
            temperature=0.3,
        )

    except Exception as e:
        raise RuntimeError(
            f"AI service request failed: {e}"
        ) from e
