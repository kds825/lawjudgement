"""
에이전트 기본 클래스
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from models.schemas import AgentProgress, AgentStatus
from services.llm_service import LLMService


class BaseAgent(ABC):
    """에이전트 기본 인터페이스"""

    def __init__(self, llm_service: LLMService) -> None:
        self.llm = llm_service
        self.progress = AgentProgress(
            agent_name=self.name,
            role=self.role,
            status=AgentStatus.PENDING,
        )

    @property
    @abstractmethod
    def name(self) -> str:
        """에이전트 이름"""
        ...

    @property
    @abstractmethod
    def role(self) -> str:
        """에이전트 역할"""
        ...

    @property
    def system_prompt(self) -> str:
        """에이전트 시스템 프롬프트"""
        return (
            f"당신은 {self.role} 역할의 법률 분석 전문가입니다. "
            "모든 응답은 한국어로 작성하십시오. "
            "근거 없는 단정을 피하고, 모든 주장에는 "
            "(a) 입력문서 인용, (b) 검색/리트리벌 출처, (c) '가정' 표시 중 하나를 포함하십시오. "
            "증거가 불충분한 경우 '증거 불충분'을 명시하고 필요한 자료를 제안하십시오."
        )

    @abstractmethod
    async def analyze(self, context: dict[str, Any]) -> str:
        """분석 수행"""
        ...

    def update_status(self, status: AgentStatus, message: str = "") -> None:
        """진행 상태 업데이트"""
        self.progress.status = status
        self.progress.message = message
