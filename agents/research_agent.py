"""
ResearchAgent - 근거 추출 및 외부 리트리벌
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from models.schemas import AgentStatus
from services.rag_service import rag_service


class ResearchAgent(BaseAgent):
    """근거 추출 및 리트리벌 에이전트"""

    @property
    def name(self) -> str:
        return "ResearchAgent"

    @property
    def role(self) -> str:
        return "리서치 (근거 추출)"

    async def analyze(self, context: dict[str, Any]) -> str:
        """근거 추출 및 검색 수행"""
        self.update_status(AgentStatus.RUNNING, "근거 추출 및 검색 중...")

        tenant_id = context.get("tenant_id", "default")
        query = f"{context.get('facts', '')} {context.get('plaintiff_claims', '')} {context.get('defendant_claims', '')}"

        # RAG 검색 수행
        search_results = rag_service.search(tenant_id, query, n_results=5)

        # 검색 결과 정리
        result_texts = []
        sources = []
        for i, result in enumerate(search_results, 1):
            result_texts.append(
                f"{i}. {result['content'][:200]}... "
                f"(관련도: {result['relevance_score']:.2f}) "
                f"{result['source']}"
            )
            sources.append(result["source"])

        search_summary = "\n".join(result_texts) if result_texts else "관련 검색 결과 없음 [증거 불충분]"

        # 추가 필요 증거 분석
        prompt = (
            f"다음 사건에 대해 추가로 필요한 증거를 제안하십시오.\n\n"
            f"【사실관계】: {context.get('facts', '')}\n"
            f"【원고 주장】: {context.get('plaintiff_claims', '')}\n"
            f"【피고 주장】: {context.get('defendant_claims', '')}\n"
            f"【검색된 근거】: {search_summary}\n\n"
            "추가로 필요한 증거 목록을 번호를 매겨 제안하십시오."
        )

        additional_evidence = await self.llm.generate(prompt, self.system_prompt)

        self.update_status(AgentStatus.COMPLETED, "근거 추출 완료")

        return f"【검색 결과 요약】\n{search_summary}\n\n【추가 필요 증거】\n{additional_evidence}"

    def get_search_results(self, tenant_id: str, query: str) -> list[dict[str, Any]]:
        """검색 결과만 반환"""
        return rag_service.search(tenant_id, query, n_results=5)
