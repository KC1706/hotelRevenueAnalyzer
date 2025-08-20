import os
from typing import Optional
import time
from utils.logger import get_logger


logger = get_logger(__name__)


def _provider() -> str:
    return (os.getenv("PROVIDER") or "gemini").strip().lower()


def generate_text(
    system: Optional[str],
    user: str,
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 1500,
) -> str:
    """Unified text generation across providers (gemini|openai)."""
    provider = _provider()

    if provider == "gemini":
        import google.generativeai as genai

        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("GOOGLE_API_KEY not set")
        genai.configure(api_key=api_key)

        model_name = model or os.getenv("GEMINI_MODEL") or "gemini-1.5-pro"
        gmodel = genai.GenerativeModel(model_name)

        full_prompt = f"{system}\n\n{user}" if system else user

        # Simple retry with exponential backoff for rate limits
        delays = [3, 6, 12]
        last_err: Optional[Exception] = None
        for idx, delay in enumerate([0] + delays):
            if delay:
                time.sleep(delay)
            try:
                resp = gmodel.generate_content(
                    full_prompt,
                    generation_config={
                        "temperature": temperature,
                        "max_output_tokens": max_tokens,
                    },
                )
                return getattr(resp, "text", "") or ""
            except Exception as e:  # noqa: BLE001
                last_err = e
                # If the exception has a retry_delay, respect the first time
                retry_delay = getattr(e, "retry_delay", None)
                if retry_delay and hasattr(retry_delay, "seconds"):
                    time.sleep(min(15, int(retry_delay.seconds)))
                logger.warning(f"Gemini call failed (attempt {idx+1}): {e}")
                continue
        logger.error(f"Gemini generation error after retries: {last_err}")
        # Fallback: try OpenAI transparently if key exists
        if os.getenv("OPENAI_API_KEY"):
            logger.info("Falling back to OpenAI provider after Gemini 429/errors")
            # Re-enter the OpenAI path below
        else:
            raise last_err or RuntimeError("Unknown Gemini error")

    # Fallback to OpenAI
    try:
        from openai import OpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        client = OpenAI(api_key=api_key)
        model_name = model or os.getenv("OPENAI_MODEL") or "gpt-4"

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": user})

        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"OpenAI generation error: {str(e)}", exc_info=True)
        raise


