"""
מודל GPT (OpenAI)
"""

import asyncio
from openai import OpenAI
from .base import BaseModel, ModelResponse

# האירועים שסוגרים את הסטרים ומחזיקים את התשובה המלאה.
# לא משתמשים ב-get_final_response של ה-SDK: בתשובה קטועה הוא זורק שגיאה והטקסט אובד.
_FINAL_EVENTS = {"response.completed", "response.incomplete", "response.failed"}


class GPTModel(BaseModel):
    """מודל GPT של OpenAI"""

    @property
    def name(self) -> str:
        return "GPT"

    def _sync_generate(self, prompt: str) -> ModelResponse:
        """קריאה סינכרונית ל-API"""
        try:
            client = OpenAI(api_key=self.api_key)

            # בלי max_output_tokens - התקרה היא זו של המודל עצמו.
            # store=False כי Responses API שומר תשובות אצל OpenAI כברירת מחדל.
            stream = client.responses.create(
                model=self.model_id,
                input=prompt,
                reasoning={"effort": self.effort},
                store=False,
                # explicit בלי אף נקודת עצירה = אין כתיבה למטמון. כל פרומפט כאן חד-פעמי,
                # וכתיבה עולה פי 1.25 ממחיר הקלט.
                # מקור: https://developers.openai.com/api/docs/guides/prompt-caching
                prompt_cache_options={"mode": "explicit"},
                stream=True
            )

            response = None
            for event in stream:
                if event.type in _FINAL_EVENTS:
                    response = event.response

            if response is None:
                raise RuntimeError("החיבור נסגר לפני שהתשובה הסתיימה")
            if response.status == "failed":
                raise RuntimeError(
                    response.error.message if response.error else "הבקשה נכשלה"
                )

            stop_reason = response.status
            if response.incomplete_details:
                stop_reason = response.incomplete_details.reason

            return self._build_response(
                response.output_text,
                stop_reason=stop_reason,
                completed=response.status == "completed"
            )

        except Exception as e:
            return ModelResponse(
                content="",
                model_name=self.name,
                success=False,
                error=str(e)
            )

    async def generate(self, prompt: str) -> ModelResponse:
        """שולח prompt ל-GPT ומחזיר תשובה (לא חוסם)"""
        return await asyncio.to_thread(self._sync_generate, prompt)
