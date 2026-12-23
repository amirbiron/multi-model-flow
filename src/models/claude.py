"""
מודל Claude (Anthropic)
"""

import asyncio
import anthropic
from .base import BaseModel, ModelResponse

# תקרת הפלט של המודל. טוקני החשיבה נספרים בתוכה, ולכן לא מצמצמים אותה.
# מקור: https://platform.claude.com/docs/en/build-with-claude/effort
_MAX_OUTPUT_TOKENS = 128_000


class ClaudeModel(BaseModel):
    """מודל Claude של Anthropic"""

    @property
    def name(self) -> str:
        return "Claude"

    def _sync_generate(self, prompt: str) -> ModelResponse:
        """קריאה סינכרונית ל-API"""
        try:
            client = anthropic.Anthropic(api_key=self.api_key)

            # סטרימינג, כי בתקרת פלט כזו ה-SDK מסרב לבקשה רגילה (עלולה להימשך מעל 10 דקות)
            with client.messages.stream(
                model=self.model_id,
                max_tokens=_MAX_OUTPUT_TOKENS,
                output_config={"effort": self.effort},
                messages=[
                    {"role": "user", "content": prompt}
                ]
            ) as stream:
                message = stream.get_final_message()

            # החשיבה תמיד פעילה, ולכן הבלוק הראשון עשוי להיות thinking ולא טקסט
            text = "".join(
                block.text for block in message.content if block.type == "text"
            )

            return self._build_response(
                text,
                stop_reason=message.stop_reason,
                completed=message.stop_reason == "end_turn"
            )

        except Exception as e:
            return ModelResponse(
                content="",
                model_name=self.name,
                success=False,
                error=str(e)
            )

    async def generate(self, prompt: str) -> ModelResponse:
        """שולח prompt ל-Claude ומחזיר תשובה (לא חוסם)"""
        return await asyncio.to_thread(self._sync_generate, prompt)
