"""
에이전트 오케스트레이터
- 멀티에이전트 분석 파이프라인 관리
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from agents.judge_agent import JudgeAgent
from agents.plaintiff_agent import PlaintiffAgent
from agents.defendant_agent import DefendantAgent
from agents.research_agent import ResearchAgent
from agents.risk_scoring import RiskScoringModule
from models.schemas import (
    AgentProgress,
    AgentStatus,
    AnalysisResult,
    CaseInput,
)
from services.audit_service import audit_service
from services.llm_service import LLMService, get_llm_service

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """멀티에이전트 오케스트레이터"""

    def __init__(self, llm_service: LLMService | None = None) -> None:
        self.llm = llm_service or get_llm_service()
        self.judge = JudgeAgent(self.llm)
        self.plaintiff = PlaintiffAgent(self.llm)
        self.defendant = DefendantAgent(self.llm)
        self.researcher = ResearchAgent(self.llm)
        self.risk_scorer = RiskScoringModule(self.llm)

    def get_agent_progress(self) -> list[AgentProgress]:
        """모든 에이전트의 진행 상황 반환"""
        return [
            self.researcher.progress,
            self.judge.progress,
            self.plaintiff.progress,
            self.defendant.progress,
            self.risk_scorer.progress,
        ]

    async def analyze_case(self, case_input: CaseInput) -> AnalysisResult:
        """전체 사건 분석 파이프라인 실행"""
        logger.info(f"사건 분석 시작: {case_input.case_title}")

        # 감사 로그 - 요청
        audit_service.log_analysis_request(case_input.tenant_id, case_input.case_title)

        # 기본 컨텍스트 구성
        context: dict[str, Any] = {
            "tenant_id": case_input.tenant_id,
            "case_title": case_input.case_title,
            "facts": case_input.facts,
            "plaintiff_claims": case_input.plaintiff_claims,
            "defendant_claims": case_input.defendant_claims,
            "evidence_summary": self._summarize_evidence(case_input.evidence_docs),
            "additional_context": case_input.additional_context,
        }

        # 1단계: 리서치 에이전트 - 근거 추출 (먼저 수행)
        research_result = await self.researcher.analyze(context)
        context["search_results"] = research_result

        # 2단계: 판사, 원고, 피고 에이전트 순차 실행 (로컬 모델 호환)
        judge_analysis = await self.judge.analyze(context)
        plaintiff_logic = await self.plaintiff.analyze(context)
        defendant_logic = await self.defendant.analyze(context)

        # 컨텍스트 업데이트
        context["judge_analysis"] = judge_analysis
        context["plaintiff_logic"] = plaintiff_logic
        context["defendant_logic"] = defendant_logic

        # 3단계: 쟁점 추출
        issues_text = await self.judge.extract_issues(context)
        issues = [
            line.strip().lstrip("0123456789.").strip()
            for line in issues_text.strip().split("\n")
            if line.strip() and not line.strip().startswith("#")
        ]

        # 4단계: 사건 요약
        case_summary = await self.judge.generate_summary(context)

        # 5단계: 반박 구조 생성
        rebuttal_prompt = (
            f"다음 원고/피고 논리에 대한 상호 반박 구조를 생성하십시오.\n\n"
            f"【원고 논리】: {plaintiff_logic}\n"
            f"【피고 논리】: {defendant_logic}\n\n"
            "원고→피고, 피고→원고 반박을 구조화하십시오."
        )
        rebuttal = await self.llm.generate(rebuttal_prompt)

        # 6단계: 리스크 점수 및 승소 가능성
        risk_score_text = await self.risk_scorer.analyze(context)
        try:
            risk_score = int(risk_score_text.strip())
        except ValueError:
            risk_score = 50

        win_probability = await self.risk_scorer.assess_win_probability(context)

        # 7단계: 추가 필요 증거 파싱
        additional_evidence_lines = []
        for line in research_result.split("【추가 필요 증거】")[-1].strip().split("\n"):
            cleaned = line.strip().lstrip("0123456789.").strip()
            if cleaned:
                additional_evidence_lines.append(cleaned)

        # 8단계: 근거 출처 수집
        sources = self._collect_sources(context, research_result)

        # 감사 로그 요약
        result = AnalysisResult(
            tenant_id=case_input.tenant_id,
            사건요약=case_summary,
            핵심쟁점=issues[:10],
            원고논리=plaintiff_logic,
            피고논리=defendant_logic,
            주요반박구조=rebuttal,
            판사중립정리=judge_analysis,
            승소가능성평가=win_probability,
            리스크점수=risk_score,
            추가필요증거=additional_evidence_lines[:10],
            근거출처=sources[:20],
        )

        # 감사 로그 - 완료
        audit_service.log_analysis_complete(
            case_input.tenant_id, result.analysis_id, case_input.case_title
        )
        result.감사로그요약 = audit_service.get_summary(
            case_input.tenant_id, result.analysis_id
        )

        logger.info(f"사건 분석 완료: {result.analysis_id}")
        return result

    @staticmethod
    def _summarize_evidence(evidence_docs: list) -> str:
        """증거 문서 요약"""
        if not evidence_docs:
            return "증거 문서 없음"

        summaries = []
        for doc in evidence_docs:
            content_preview = doc.content[:200] + "..." if len(doc.content) > 200 else doc.content
            summaries.append(
                f"- [{doc.doc_type}] {doc.title}: {content_preview}"
            )
        return "\n".join(summaries)

    @staticmethod
    def _collect_sources(context: dict[str, Any], research_result: str) -> list[str]:
        """근거 출처 수집"""
        sources = []

        # 입력문서 인용
        if context.get("evidence_summary") and context["evidence_summary"] != "증거 문서 없음":
            sources.append("[입력문서 인용] 제출된 증거 문서 기반 분석")

        # 검색 출처
        if "검색 출처" in research_result:
            sources.append("[검색 출처] RAG 벡터 검색 기반 근거 추출")

        # 가정
        sources.append("[가정] 제공된 사실관계 및 주장에 기반한 법률적 추론")
        sources.append("[가정] Mock LLM 기반 분석 결과 (실제 LLM 연결 시 정확도 향상)")

        return sources
