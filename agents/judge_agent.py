"""
JudgeAgent - 중립 요약 및 쟁점 판단 구조화
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from models.schemas import AgentStatus


class JudgeAgent(BaseAgent):
    """판사 시각 중립 분석 에이전트"""

    @property
    def name(self) -> str:
        return "JudgeAgent"

    @property
    def role(self) -> str:
        return "판사 (중립 분석)"

    async def analyze(self, context: dict[str, Any]) -> str:
        """중립적 사건 분석 및 쟁점 정리"""
        self.update_status(AgentStatus.RUNNING, "중립 분석 수행 중...")

        prompt = (
            f"다음 사건에 대해 판사의 시각에서 중립적으로 분석하십시오.\n\n"
            f"【사건 제목】: {context.get('case_title', '미상')}\n"
            f"【사실관계】: {context.get('facts', '제공되지 않음')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '제공되지 않음')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '제공되지 않음')}\n"
            f"【증거 문서】: {context.get('evidence_summary', '없음')}\n"
            f"【검색 결과】: {context.get('search_results', '없음')}\n\n"
            "다음 항목을 포함하여 분석하십시오:\n"
            "1. 사건 요약\n"
            "2. 양측 주장의 타당성\n"
            "3. 쟁점에 대한 중립적 정리\n"
            "4. 증거 불충분 사항 명시"
        )

        result = await self.llm.generate(prompt, self.system_prompt)
        self.update_status(AgentStatus.COMPLETED, "중립 분석 완료")
        return result

    async def extract_issues(self, context: dict[str, Any]) -> str:
        """핵심 쟁점 추출"""
        prompt = (
            f"다음 사건의 핵심 쟁점을 추출하십시오.\n\n"
            f"【사실관계】: {context.get('facts', '')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '')}\n\n"
            "각 쟁점에 대해 번호를 매기고, 근거 출처를 표시하십시오."
        )

        return await self.llm.generate(prompt, self.system_prompt)

    async def generate_summary(self, context: dict[str, Any]) -> str:
        """사건 요약 생성"""
        prompt = (
            f"다음 사건을 간결하게 요약하십시오.\n\n"
            f"【사건 제목】: {context.get('case_title', '미상')}\n"
            f"【사실관계】: {context.get('facts', '')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '')}\n\n"
            "핵심 쟁점과 양측 입장을 균형 있게 포함하십시오."
        )

        return await self.llm.generate(prompt, self.system_prompt)
