from backend.core.ai_brain import ask_ai


def generate_teacher_response(question: str, conversation=None):
    if not question or not question.strip():
        return {"answer": "Please enter a question."}

    history_text = ""
    if conversation:
        history_text = "\n\nPrevious conversation (use this only to understand follow-up references):\n"
        history_text += "\n".join(f"{item['role'].upper()}: {item['content']}" for item in conversation[-16:])

    prompt = f"""You are a friendly expert college teacher. Explain in simple, clear English first.
Use familiar Telugu words in Roman letters only if genuinely helpful. Never use Telugu script.
Keep technical terms in English, give a simple example, and answer follow-up questions using the conversation context.
For exam preparation, use clear headings, definitions, key points, and 2-mark/5-mark formats when requested.
{history_text}

STUDENT QUESTION:
{question}
"""
    answer = ask_ai(prompt)
    return {"question": question, "answer": answer}
