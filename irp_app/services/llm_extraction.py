"""LLM-based extraction of breach notification law data from statute text."""
import json
from pathlib import Path

from irp_app.config import settings

PROMPTS_DIR = Path(__file__).parent.parent.parent / "scripts" / "prompts"


def _load_prompt(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.txt"
    return path.read_text()


def _get_client():
    """Get Anthropic client. Raises if no API key configured."""
    if not settings.ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not configured. Set it in .env to use LLM features."
        )
    import anthropic
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def extract_from_statute(statute_text: str) -> dict:
    """Extract structured jurisdiction data from statute text using Claude.

    Returns the extracted data as a dict. This data should always be
    reviewed by a human before being saved to the database.
    """
    client = _get_client()
    system_prompt = _load_prompt("extraction")

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": f"Extract breach notification law data from the following statute text:\n\n{statute_text}",
            }
        ],
    )

    # Parse JSON from response
    response_text = message.content[0].text
    # Handle potential markdown code blocks
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0]

    return json.loads(response_text.strip())


def review_extraction(extraction: dict, statute_text: str) -> dict:
    """Review an extraction for accuracy using Claude.

    Returns a review result with status, confidence, issues, and
    optionally revised data.
    """
    client = _get_client()
    system_prompt = _load_prompt("review")

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Review the following extraction:\n\n"
                    f"EXTRACTED DATA:\n```json\n{json.dumps(extraction, indent=2)}\n```\n\n"
                    f"ORIGINAL STATUTE TEXT:\n{statute_text}"
                ),
            }
        ],
    )

    response_text = message.content[0].text
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0]

    return json.loads(response_text.strip())
