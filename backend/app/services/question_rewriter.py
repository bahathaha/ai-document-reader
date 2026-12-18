from typing import Dict, List, Optional

from openai import OpenAI

from app.core.config import settings


client = OpenAI(
    api_key=settings.groq_api_key,
    base_url="https://api.groq.com/openai/v1",
)


def build_history_text(chat_history: Optional[List[Dict]]) -> str:
    if not chat_history:
        return ""

    lines = []

    for message in chat_history:
        role = message.get("role", "")
        content = message.get("content", "")
        lines.append(f"{role}: {content}")

    return "\n".join(lines)


def rewrite_question(
    question: str,
    chat_history: Optional[List[Dict]] = None,
) -> str:
    """
    Rewrite a follow-up question into a standalone QUESTION using chat history.
    The output must be a question, not an answer.
    """
    history_text = build_history_text(chat_history)

    if not history_text.strip():
        return question

    prompt = f"""
You are a part that rewrites questions for the RAG system.

The only task:
Rewrite the current question into ONE independent, clear question to use for retrieval/search.

Mandatory rule:
- Only return exactly one question.
- The return sentence has to be a question.
- Not answering the question.
- Don't turn the question into a statement.
- Don't add leading phrases like 'The rewritten question is:'.
- No explanation.
- Don't use information from chat history to answer.
- Only use Chat history to understand pronouns or vague phrases like 'it', 'that', 'what about ...'.
- If the current question is clear, keep the question as it is.

Correct example:
Current question: What about Pinecone?
Standalone question: What is Pinecone used for in the Smart Document Assistant RAG system?

Wrong example:
Current question: What about Pinecone?
Standalone question: Pinecone is used to store vector embeddings and for semantic search.
Chat history:
{history_text}

Current question:
{question}

Standalone question:
""".strip()

    response = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You rewrite follow-up questions into standalone questions for retrieval. "
                    "Return only one question. Never answer the question."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.0,
        max_tokens=120,
    )

    rewritten = response.choices[0].message.content.strip()

    rewritten = clean_rewritten_question(
        rewritten=rewritten,
        original_question=question,
    )

    return rewritten


def clean_rewritten_question(
    rewritten: str,
    original_question: str,
) -> str:
    """
    Clean model output and make sure rewritten output is still a question.
    """
    if not rewritten or not rewritten.strip():
        return original_question

    rewritten = rewritten.strip()

    prefixes_to_remove = [
        "The rewritten question is:",
        "The question has been rewritten as:",
        "Standalone question:",
        "Rewritten question:",
        "Question:",
    ]

    for prefix in prefixes_to_remove:
        if rewritten.lower().startswith(prefix.lower()):
            rewritten = rewritten[len(prefix):].strip()

    lines = [line.strip() for line in rewritten.splitlines() if line.strip()]
    if lines:
        rewritten = lines[-1]

    # Nếu output là câu khẳng định, nhiều khả năng model đã trả lời thay vì rewrite.
    question_markers = [
        "?",
        " what",
        " which",
        " why",
        " how",
        " why",
        " how much",
        " when",
        " where",
        " who",
        " is it",
        " good or not",
    ]

    lower_rewritten = rewritten.lower()

    is_question = any(marker in lower_rewritten for marker in question_markers)

    if not is_question:
        # fallback: keep the original question if the model answers the task incorrectly
        return original_question

    if not rewritten.endswith("?"):
        rewritten = rewritten.rstrip(".") + "?"

    return rewritten
