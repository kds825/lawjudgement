"""
RiskScoringModule - 리스크 점수 산정
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from models.schemas import AgentStatus, WinProbabilityAssessment


class RiskScoringModule(BaseAgent):
    """리스크 점수 산정 모듈"""

    @property
    def name(self) -> str:
        return "RiskScoringModule"

    @property
    def role(self) -> str:
        return "리스크 평가"

    async def analyze(self, context: dict[str, Any]) -> str:
        """리스크 점수 및 승소 가능성 평가"""
        self.update_status(AgentStatus.RUNNING, "리스크 평가 중...")

        prompt = (
            f"다음 사건의 리스크 점수(0~100)를 산정하십시오.\n\n"
            f"【사실관계】: {context.get('facts', '')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '')}\n"
            f"【원고 논리】: {context.get('plaintiff_logic', '')}\n"
            f"【피고 논리】: {context.get('defendant_logic', '')}\n"
            f"【판사 분석】: {context.get('judge_analysis', '')}\n\n"
            "숫자만 응답하십시오 (0~100)."
        )

        score_text = await self.llm.generate(prompt, self.system_prompt)

        # 점수 파싱
        try:
            score = int("".join(filter(str.isdigit, score_text[:10])))
            score = max(0, min(100, score))
        except (ValueError, IndexError):
            score = 50  # 기본값

        self.update_status(AgentStatus.COMPLETED, f"리스크 점수: {score}")
        return str(score)

    async def assess_win_probability(self, context: dict[str, Any]) -> WinProbabilityAssessment:
        """승소 가능성 평가"""
        prompt = (
            f"다음 사건의 승소 가능성을 평가하십시오.\n\n"
            f"【원고 논리】: {context.get('plaintiff_logic', '')}\n"
            f"【피고 논리】: {context.get('defendant_logic', '')}\n"
            f"【판사 분석】: {context.get('judge_analysis', '')}\n\n"
            "원고와 피고 각각의 승소 가능성을 Low/Medium/High로 평가하고 이유를 설명하십시오."
        )

        result = await self.llm.generate(prompt, self.system_prompt)

        # 간단한 파싱 (Mock 모드에서도 동작)
        plaintiff_prob = "Medium"
        defendant_prob = "Medium"
        reason = result

        if "High" in result and "원고" in result.split("High")[0][-20:]:
            plaintiff_prob = "High"
            defendant_prob = "Low"
        elif "Low" in result and "원고" in result.split("Low")[0][-20:]:
            plaintiff_prob = "Low"
            defendant_prob = "High"

        return WinProbabilityAssessment(
            원고=plaintiff_prob,
            피고=defendant_prob,
            이유=reason[:500],
        )
