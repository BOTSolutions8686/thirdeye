import os
import logging
import json
from typing import Optional

logger = logging.getLogger(__name__)


def get_summary_prompt(transcript: str, meeting_title: str) -> str:
    return f"""You are a professional meeting notes assistant. Analyze the following meeting transcript and produce structured meeting notes.

Meeting Title: {meeting_title}

Transcript:
{transcript}

Produce meeting notes in the following JSON format exactly:
{{
  "summary": "2-3 sentence overview of what the meeting was about",
  "key_points": ["point 1", "point 2", "point 3"],
  "action_items": [
    {{"task": "description of task", "owner": "person responsible or Unknown", "deadline": "deadline if mentioned or Not specified"}}
  ],
  "decisions": ["decision 1", "decision 2"],
  "next_steps": ["next step 1", "next step 2"]
}}

Return only valid JSON. No markdown, no explanation, no preamble."""


def summarize_with_ollama(transcript: str, meeting_title: str, base_url: str, model: str) -> Optional[dict]:
    try:
        import urllib.request
        import urllib.error

        prompt = get_summary_prompt(transcript, meeting_title)
        payload = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=120) as response:
            data = json.loads(response.read())
            content = data["choices"][0]["message"]["content"]
            return json.loads(content.strip())
    except Exception as e:
        logger.error(f"Ollama summarization error: {e}")
        return None


def summarize_with_anthropic(transcript: str, meeting_title: str, api_key: str, model: str) -> Optional[dict]:
    try:
        import urllib.request
        prompt = get_summary_prompt(transcript, meeting_title)
        payload = json.dumps({
            "model": model or "claude-haiku-4-5-20251001",
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}]
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            data = json.loads(response.read())
            content = data["content"][0]["text"]
            return json.loads(content.strip())
    except Exception as e:
        logger.error(f"Anthropic summarization error: {e}")
        return None


def summarize_with_openai(transcript: str, meeting_title: str, api_key: str, model: str) -> Optional[dict]:
    try:
        import urllib.request
        prompt = get_summary_prompt(transcript, meeting_title)
        payload = json.dumps({
            "model": model or "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"}
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            data = json.loads(response.read())
            content = data["choices"][0]["message"]["content"]
            return json.loads(content.strip())
    except Exception as e:
        logger.error(f"OpenAI summarization error: {e}")
        return None


def generate_summary(transcript: str, meeting_title: str, user_settings=None) -> Optional[dict]:
    """Generate meeting summary using configured LLM provider."""
    if not transcript or len(transcript.strip()) < 50:
        logger.info("Transcript too short for summarization")
        return None

    # Get provider config — user settings take priority over env vars
    provider = "disabled"
    model = None
    api_key = None
    base_url = None

    if user_settings:
        provider = user_settings.llm_provider or "disabled"
        model = user_settings.llm_model
        api_key = user_settings.llm_api_key
        base_url = user_settings.llm_base_url

    # Fall back to env vars if user hasn't configured
    if provider == "disabled":
        provider = os.getenv("LLM_PROVIDER", "disabled")
        model = model or os.getenv("LLM_MODEL")
        api_key = api_key or os.getenv("LLM_API_KEY")
        base_url = base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434")

    if provider == "disabled":
        logger.info("Summarization disabled")
        return None

    logger.info(f"Generating summary via {provider} ({model})")

    if provider == "ollama":
        return summarize_with_ollama(transcript, meeting_title, base_url or "http://localhost:11434", model or "qwen3:14b")
    elif provider == "anthropic":
        if not api_key:
            logger.error("Anthropic API key not configured")
            return None
        return summarize_with_anthropic(transcript, meeting_title, api_key, model)
    elif provider == "openai":
        if not api_key:
            logger.error("OpenAI API key not configured")
            return None
        return summarize_with_openai(transcript, meeting_title, api_key, model)

    return None
