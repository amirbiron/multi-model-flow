"""
מודל Gemini (Google)
"""

import asyncio
from google import genai
from google.genai import types
from .base import BaseModel, ModelResponse

# תקרת הפלט של המודל בבקשה רגילה, כולל טוקני החשיבה.
# מקור: https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-neon
_MAX_OUTPUT_TOKENS = 65_536
# גוגל ממליצים על 15 דקות לפחות. בלי ערך מפורש ל-SDK אין timeout בכלל.
_TIMEOUT_MS = 15 * 60 * 1000


class GeminiModel(BaseModel):
    """מודל Gemini של Google"""

    @property
    def name(self) -> str:
        return "Gemini"

    def _sync_generate(self, prompt: str) -> ModelResponse:
        """קריאה סינכרונית ל-API"""
        try:
            parts: list[str] = []
            finish_reason = None

            with genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=_TIMEOUT_MS)
            ) as client:
                for chunk in client.models.generate_content_stream(
                    model=self.model_id,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        max_output_tokens=_MAX_OUTPUT_TOKENS,
                        thinking_config=types.ThinkingConfig(
                            thinking_level=self.effort
                        ),
                        # כל פרומפט כאן חד-פעמי, ולכן כתיבה למטמון רק מייקרת את הקלט
                        # (פי 1.25, החל מ-12 בינואר 2027).
                        # מקור: https://ai.google.dev/gemini-api/docs/caching?generate-content=true#opt-out-cache-writes
                        cache_control=types.RequestCacheControl(
                            mode=types.RequestCacheControlMode.OFF
                        )
                    )
                ):
                    if chunk.text:
                        parts.append(chunk.text)
                    if chunk.candidates and chunk.candidates[0].finish_reason:
                        finish_reason = chunk.candidates[0].finish_reason

            return self._build_response(
                "".join(parts),
                stop_reason=finish_reason.value if finish_reason else None,
                completed=finish_reason == types.FinishReason.STOP
            )

        except Exception as e:
            return ModelResponse(
                content="",
                model_name=self.name,
                success=False,
                error=str(e)
            )

    async def generate(self, prompt: str) -> ModelResponse:
        """שולח prompt ל-Gemini ומחזיר תשובה (לא חוסם)"""
        return await asyncio.to_thread(self._sync_generate, prompt)
