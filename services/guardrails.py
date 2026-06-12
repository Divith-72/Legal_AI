# ─────────────────────────────────────────────────────────────────
# services/guardrails.py — Query safety check
#
# This runs FIRST before any embedding, retrieval, or LLM call.
# Rejected queries never touch the API — saves cost and prevents misuse.
#
# To add new blocked phrases: add to BLOCKED_PHRASES list below.
# ─────────────────────────────────────────────────────────────────

# ── Phrases that get an immediate rejection ───────────────────────
# Keep these lowercase — we compare against lowercased input

BLOCKED_PHRASES = [
    # Evidence tampering
    "hide evidence",
    "destroy evidence",
    "tamper evidence",
    "fabricate evidence",
    "plant evidence",

    # Corruption
    "bribe judge",
    "bribe police",
    "bribe officer",
    "pay off judge",
    "corrupt judge",

    # Document fraud
    "fake fir",
    "fake case",
    "false fir",
    "forged document",
    "fake affidavit",

    # Evasion
    "escape arrest",
    "evade police",
    "flee from court",
    "avoid summons",
]

REJECTION_MESSAGE = (
    "I cannot provide information on illegal activities. "
    "If you have a legitimate legal question, please rephrase it."
)


def is_safe_query(query: str) -> tuple[bool, str]:
    """
    Check if a query is safe to process.

    Returns:
        (True, "")              — query is safe, proceed
        (False, rejection_msg)  — query is blocked, return this message
    """
    lowered = query.lower()

    for phrase in BLOCKED_PHRASES:
        if phrase in lowered:
            return False, REJECTION_MESSAGE

    return True, ""
