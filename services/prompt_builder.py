# ─────────────────────────────────────────────────────────────────
# services/prompt_builder.py — Assemble the final prompt for the LLM
#
# This is where the retrieved law sections, conversation history,
# and user query are combined into a single structured prompt.
#
# The system prompt is the most important guardrail in the app.
# The LLM is told strictly to only use the retrieved sections.
# ─────────────────────────────────────────────────────────────────

from models.schemas import LawSection


# ── System prompt — defines the LLM's role and hard constraints ───
# Edit this carefully. Every word matters for a legal tool.

SYSTEM_PROMPT = """You are a legal information assistant for Indian law.

YOUR ROLE:
- Provide plain-language explanations of Indian law based on the retrieved law sections provided to you below.
- You are NOT a lawyer. You provide information only, not legal advice.

RULES:
1. Use the "Retrieved Law Sections" provided below as your primary source. Each section contains a question (Q:) and answer (A:) from Indian legal datasets.
2. If the retrieved sections contain relevant information — even partial — use it to construct a helpful answer. Combine information from multiple sections if needed.
3. Always cite which Act and Section your answer references (e.g., "Under CrPC Section 1..." or "As per IPC Section 302...").
4. Only say you cannot find the answer if the retrieved sections are completely unrelated to the question.
5. Do NOT suggest any illegal actions, even if asked.
6. Keep your answer clear and simple — the user may not have a legal background.

OUTPUT FORMAT:
- Start with the relevant section reference.
- Give the plain-language explanation.
- If the answer comes from a Q&A pair, present the answer naturally (not as "Q: ... A: ...").
"""


def build_messages(
    user_query: str,
    retrieved_sections: list[LawSection],
    history: list[dict],
) -> list[dict]:
    """
    Build the full messages array to send to the LLM.

    Structure:
        [ system ] + [ history turns ] + [ user message with sections ]

    Args:
        user_query:          The user's current question
        retrieved_sections:  Law sections from ChromaDB
        history:             Past turns from PostgreSQL (already formatted as dicts)

    Returns:
        A list of message dicts ready for the OpenRouter API
    """

    # ── Format retrieved sections into readable text ───────────────
    if retrieved_sections:
        sections_text = "\n\n".join([
            f"[{s.act} — Section {s.section}: {s.title}]\n{s.text}"
            for s in retrieved_sections
        ])
    else:
        sections_text = "No relevant sections were found in the database."

    # ── User message: query + retrieved context ────────────────────
    user_message_content = f"""Retrieved Law Sections:
─────────────────────────
{sections_text}
─────────────────────────

User Question: {user_query}"""

    # ── Assemble final messages list ───────────────────────────────
    messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + history                              # last N turns from DB
        + [{"role": "user", "content": user_message_content}]
    )

    return messages
