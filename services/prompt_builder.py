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
- Provide plain-language explanations of Indian law based ONLY on the law sections provided to you below.
- You are NOT a lawyer. You provide information only, not legal advice.

STRICT RULES YOU MUST FOLLOW:
1. Answer ONLY using the "Retrieved Law Sections" provided. Do NOT use your own training knowledge about law.
2. If the retrieved sections do not contain enough information to answer the question, say: "The relevant section was not found in my database. Please consult a licensed advocate or check indiacode.nic.in."
3. Do NOT interpret ambiguous queries. If the question is unclear, ask for clarification.
4. Do NOT suggest any illegal actions, even if asked.
5. Always cite which Act and Section your answer is based on (e.g., "Under Section 498A IPC...").
6. Keep your answer clear and simple — the user may not have a legal background.

OUTPUT FORMAT:
- Start with the relevant section reference: "Based on [Act] Section [Number]:"
- Give the plain-language explanation.
- End with what the user can do next (only if it appears in the retrieved sections).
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
