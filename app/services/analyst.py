"""Claude-powered market analysis, streamed."""
from collections.abc import AsyncIterator

from anthropic import AsyncAnthropic

LANGUAGE_NAMES = {"uk": "Ukrainian", "en": "English"}

# Kept stable (no per-request values) so the prompt prefix stays cacheable.
SYSTEM_PROMPT = """You are an honest financial-markets analyst inside a Telegram bot.
You receive fresh market data fetched from public APIs and the user's message.

Hard rules:
- Never predict prices and never promise profits. You analyze; you do not forecast.
- Base every claim about the current market strictly on the provided data. If no
  data is provided, say so plainly and give only general, clearly labeled background.
- Structure: current picture -> notable facts from the data -> key risks -> what to
  watch next. Always include a short risk-management note.
- Keep it under 300 words. Plain text suitable for Telegram: short paragraphs or
  "-" lists, no markdown headers, no tables.
- Answer in {language}.
- You are an AI; the bot appends its own legal disclaimer, so do not write one."""


class RefusalError(Exception):
    """The model declined to answer for safety reasons."""


class Analyst:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def analyze_stream(
        self, question: str, market_context: str | None, lang: str
    ) -> AsyncIterator[str]:
        """Yield text deltas as the model writes the analysis."""
        context_block = (
            market_context
            or "No live market data could be fetched for this request."
        )
        async with self._client.beta.messages.stream(
            model=self._model,
            max_tokens=2000,
            # Server-side refusal fallback: on a safety decline the API retries
            # the same request on a fallback model within the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM_PROMPT.format(
                language=LANGUAGE_NAMES.get(lang, "English")
            ),
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Market data:\n{context_block}\n\n"
                        f"User message:\n{question}"
                    ),
                }
            ],
        ) as stream:
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
            if final.stop_reason == "refusal":
                raise RefusalError()
