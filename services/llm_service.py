"""
LLM 서비스 — Ollama 네이티브 API 우선, OpenAI 호환 API 폴백
.env의 LLM_API_KEY, LLM_MODEL, LLM_BASE_URL 3개만 바꾸면
OpenAI / Gemini / Anthropic / Ollama / LM Studio 즉시 전환
"""
from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_DEFAULT = "당신은 한국 법률 분석 전문가입니다. 모든 답변을 한국어로 작성하십시오."


def _is_ollama() -> bool:
    """Ollama 서버인지 판별"""
    return settings.LLM_API_KEY.lower() == "ollama" or "11434" in settings.LLM_BASE_URL


class LLMService:
    """LLM 클라이언트 — Ollama 네이티브 API 우선 사용"""

    def __init__(self) -> None:
        self.model = settings.LLM_MODEL
        self.use_ollama_native = _is_ollama()

        if self.use_ollama_native:
            # Ollama: /v1 제거하고 네이티브 API 직접 사용
            base = settings.LLM_BASE_URL.rstrip("/")
            if base.endswith("/v1"):
                base = base[:-3]
            self.ollama_base = base
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=30.0))
            logger.info(
                f"LLM 연결 (Ollama 네이티브): model={self.model}, base_url={self.ollama_base}"
            )
        else:
            from openai import AsyncOpenAI

            self._openai = AsyncOpenAI(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
                timeout=600.0,
            )
            logger.info(
                f"LLM 연결 (OpenAI 호환): model={self.model}, base_url={settings.LLM_BASE_URL}"
            )

    async def generate(self, prompt: str, system_prompt: str = "") -> str:
        """프롬프트에 대한 응답 생성"""
        if self.use_ollama_native:
            return await self._generate_ollama(prompt, system_prompt)
        return await self._generate_openai(prompt, system_prompt)

    async def _generate_ollama(self, prompt: str, system_prompt: str = "") -> str:
        """Ollama 네이티브 /api/chat 엔드포인트 사용"""
        url = f"{self.ollama_base}/api/chat"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or SYSTEM_PROMPT_DEFAULT},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": settings.LLM_TEMPERATURE,
                "num_predict": settings.LLM_MAX_TOKENS,
            },
        }

        try:
            response = await self._client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            content = data.get("message", {}).get("content", "")
            logger.info(f"Ollama 응답 수신 (길이: {len(content)})")
            return content
        except httpx.TimeoutException:
            logger.error("Ollama 응답 타임아웃 (600초 초과)")
            return "[오류] LLM 응답 시간 초과. Ollama 서버 상태를 확인하세요."
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP 오류: {e.response.status_code} - {e.response.text}")
            return f"[오류] Ollama 서버 오류: {e.response.status_code}"
        except httpx.ConnectError:
            logger.error(f"Ollama 연결 실패: {self.ollama_base}")
            return "[오류] Ollama 서버에 연결할 수 없습니다. ollama serve 실행 여부를 확인하세요."

    async def _generate_openai(self, prompt: str, system_prompt: str = "") -> str:
        """OpenAI 호환 API 사용"""
        messages = [
            {"role": "system", "content": system_prompt or SYSTEM_PROMPT_DEFAULT},
            {"role": "user", "content": prompt},
        ]

        response = await self._openai.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=settings.LLM_MAX_TOKENS,
            temperature=settings.LLM_TEMPERATURE,
        )
        return response.choices[0].message.content or ""

    async def generate_json(self, prompt: str, system_prompt: str = "") -> dict[str, Any]:
        """JSON 형식 응답 생성"""
        text = await self.generate(prompt, system_prompt)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"result": text}


def get_llm_service() -> LLMService:
    """LLM 서비스 인스턴스 반환"""
    return LLMService()
