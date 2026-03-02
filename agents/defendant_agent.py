"""
DefendantAgent - 피고 논리 구조화
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from models.schemas import AgentStatus


class DefendantAgent(BaseAgent):
    """피고 측 논리 분석 에이전트"""

    @property
    def name(self) -> str:
        return "DefendantAgent"

    @property
    def role(self) -> str:
        return "피고 대리인"

    async def analyze(self, context: dict[str, Any]) -> str:
        """피고 논리 구조화"""
        self.update_status(AgentStatus.RUNNING, "피고 논리 분석 중...")

        prompt = (
            f"다음 사건에서 피고의 입장을 대리하여 논리를 구조화하십시오.\n\n"
            f"【사건 제목】: {context.get('case_title', '미상')}\n"
            f"【사실관계】: {context.get('facts', '')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '')}\n"
            f"【증거 문서】: {context.get('evidence_summary', '없음')}\n"
            f"【검색 결과】: {context.get('search_results', '없음')}\n\n"
            "피고의 논리를 다음과 같이 구조화하십시오:\n"
            "1. 핵심 항변 사유\n"
            "2. 법적 근거\n"
            "3. 사실적 근거\n"
            "4. 원고 주장에 대한 반박\n"
            "각 항목에 근거 출처를 표시하십시오."
        )

        result = await self.llm.generate(prompt, self.system_prompt)
        self.update_status(AgentStatus.COMPLETED, "피고 논리 분석 완료")
        return result
