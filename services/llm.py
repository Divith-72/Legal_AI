# ─────────────────────────────────────────────────────────────────
# services/llm.py — Send prompt to OpenRouter and get a response
#
# To swap the LLM model: change OPENROUTER_MODEL in .env
# To swap the provider entirely: change OPENROUTER_BASE_URL in .env
#   (Any OpenAI-compatible API will work with this code)
# ─────────────────────────────────────────────────────────────────

import httpx
from config import settings


async def call_llm(messages: list[dict]) -> str:
    """
    Send a messages array to OpenRouter and return the response text.

    Args:
        messages: List of {"role": ..., "content": ...} dicts

    Returns:
        The assistant's response as a plain string

    Raises:
        RuntimeError on API errors
    """
    url = f"{settings.OPENROUTER_BASE_URL}/chat/completions"

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        # OpenRouter uses these headers to track usage in their dashboard
        "HTTP-Referer": "https://legalai-india.app",
        "X-Title": "LegalAI India",
    }

    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": messages,
        "temperature": 0.1,    # low temperature = more factual, less creative
        "max_tokens": 1024,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            error_body = e.response.text
            raise RuntimeError(
                f"OpenRouter API error {e.response.status_code}: {error_body}"
            )
        except httpx.TimeoutException:
            raise RuntimeError(
                "OpenRouter request timed out. The model may be overloaded — try again."
            )

    data = response.json()

    # Extract the assistant's text from the standard OpenAI-compatible response
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Unexpected response shape from OpenRouter: {data}")
