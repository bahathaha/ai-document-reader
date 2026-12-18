from typing import Dict, List, Optional

from openai import OpenAI

from app.core.config import settings


client = OpenAI(
    api_key=settings.groq_api_key,
    base_url="https://api.groq.com/openai/v1",
)


def build_context_text(contexts: List[Dict]) -> str:
    if not contexts:
        return ""

    context_parts = []

    for idx, item in enumerate(contexts, start=1):
        source_text = item.get("text", "")
        score = item.get("score", "")
        document_id = item.get("document_id", "")
        chunk_index = item.get("chunk_index", "")
        page = item.get("page", "")

        context_parts.append(
            f"""
[Source {idx}]
Document ID: {document_id}
Chunk index: {chunk_index}
Page: {page}
Similarity score: {score}
Content:
{source_text}
""".strip()
        )

    return "\n\n".join(context_parts)


def build_history_text(chat_history: Optional[List[Dict]]) -> str:
    if not chat_history:
        return ""

    lines = []

    for message in chat_history:
        role = message.get("role", "")
        content = message.get("content", "")
        lines.append(f"{role}: {content}")

    return "\n".join(lines)


def generate_answer(
    question: str,
    contexts: List[Dict],
    chat_history: Optional[List[Dict]] = None,
) -> str:
    context_text = build_context_text(contexts)
    history_text = build_history_text(chat_history)

    user_prompt = f"""
You are a Q&A assistant for documents in the Smart Document Assistant RAG project.

Task:
- Only answer based on the provided Context.
- You can use Chat history to understand the user's follow-up questions.
- If the context doesn't have enough information to answer, say: 'I haven't found this information in the provided documents'."
- Answer in English.
- Answer clearly and concisely.
- At the end of the answer, add a 'References' section and specify the Source number, Document ID, Page, Chunk index if available.

Chat history:
{history_text}

Context:
{context_text}

User's question:
{question}
""".strip()

    response = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {
                "role": "system",
                "content": "You are a careful document question-answering assistant.",
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        temperature=0.2,
        max_tokens=800,
    )

    return response.choices[0].message.content
