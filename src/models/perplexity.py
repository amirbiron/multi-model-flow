"""
מודל Perplexity (Sonar)
לחיפוש איכותי ואמין ברשת
"""

import asyncio
from openai import OpenAI
from .base import BaseModel, ModelResponse


class PerplexityModel(BaseModel):
    """
    מודל Perplexity (Sonar).
    מיוחד לחיפוש ברשת - כולל מקורות ומידע עדכני.
    משתמש ב-OpenAI SDK עם base_url שונה.
    """

    @property
    def name(self) -> str:
        return "Perplexity"

    def _sync_generate(self, prompt: str) -> ModelResponse:
        """קריאה סינכרונית ל-API"""
        try:
            client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.perplexity.ai"
            )

            response = client.chat.completions.create(
                model=self.model_id,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            choice = response.choices[0]

            return self._build_response(
                choice.message.content,
                stop_reason=choice.finish_reason,
                completed=choice.finish_reason != "length"
            )

        except Exception as e:
            return ModelResponse(
                content="",
                model_name=self.name,
                success=False,
                error=str(e)
            )

    async def generate(self, prompt: str) -> ModelResponse:
        """שולח prompt ל-Perplexity ומחזיר תשובה (לא חוסם)"""
        return await asyncio.to_thread(self._sync_generate, prompt)
