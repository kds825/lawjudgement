"""
Pydantic v2 데이터 모델 정의
- 사건 입력/출력 스키마
- 테넌트 모델
- 감사 로그 모델
"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ─── 열거형 ───────────────────────────────
class WinProbability(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class AgentStatus(str, Enum):
    PENDING = "대기"
    RUNNING = "실행 중"
    COMPLETED = "완료"
    FAILED = "실패"


# ─── 테넌트 ───────────────────────────────
class TenantCreateRequest(BaseModel):
    """테넌트 생성 요청"""
    tenant_name: str = Field(..., description="테넌트 이름")
    description: str = Field(default="", description="테넌트 설명")


class TenantResponse(BaseModel):
    """테넌트 응답"""
    tenant_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tenant_name: str
    description: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─── 증거 문서 ────────────────────────────
class EvidenceDocument(BaseModel):
    """증거 문서"""
    doc_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(..., description="문서 제목")
    content: str = Field(..., description="문서 내용")
    doc_type: str = Field(default="일반", description="문서 유형 (계약서/판례/진술서 등)")
    metadata: dict[str, Any] = Field(default_factory=dict, description="추가 메타데이터")


# ─── 문서 수집 ────────────────────────────
class IngestDocsRequest(BaseModel):
    """문서 수집 요청"""
    tenant_id: str = Field(..., description="테넌트 ID")
    documents: list[EvidenceDocument] = Field(..., description="수집할 문서 목록")


class IngestDocsResponse(BaseModel):
    """문서 수집 응답"""
    tenant_id: str
    ingested_count: int
    doc_ids: list[str]
    message: str = "문서 수집이 완료되었습니다."


# ─── 사건 분석 입력 ───────────────────────
class CaseInput(BaseModel):
    """사건 분석 입력"""
    tenant_id: str = Field(..., description="테넌트 ID")
    case_title: str = Field(..., description="사건 제목")
    facts: str = Field(..., description="사실관계")
    plaintiff_claims: str = Field(..., description="원고 주장")
    defendant_claims: str = Field(..., description="피고 주장")
    evidence_docs: list[EvidenceDocument] = Field(
        default_factory=list, description="증거 문서 목록"
    )
    additional_context: str = Field(default="", description="추가 맥락 정보")


# ─── 근거 출처 ────────────────────────────
class EvidenceSource(BaseModel):
    """근거 출처 매핑"""
    source_type: str = Field(..., description="출처 유형: 입력문서 인용 / 검색 출처 / 가정")
    reference: str = Field(..., description="출처 상세")
    relevance: str = Field(default="", description="관련성 설명")


# ─── 승소 가능성 평가 ─────────────────────
class WinProbabilityAssessment(BaseModel):
    """승소 가능성 평가"""
    원고: str = Field(default="Medium", description="원고 승소 가능성 (Low/Medium/High)")
    피고: str = Field(default="Medium", description="피고 승소 가능성 (Low/Medium/High)")
    이유: str = Field(default="", description="평가 근거")


# ─── 분석 결과 ────────────────────────────
class AnalysisResult(BaseModel):
    """사건 분석 결과 (출력 JSON 구조)"""
    tenant_id: str = ""
    analysis_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    사건요약: str = ""
    핵심쟁점: list[str] = Field(default_factory=list)
    원고논리: str = ""
    피고논리: str = ""
    주요반박구조: str = ""
    판사중립정리: str = ""
    승소가능성평가: WinProbabilityAssessment = Field(
        default_factory=WinProbabilityAssessment
    )
    리스크점수: int = Field(default=50, ge=0, le=100)
    추가필요증거: list[str] = Field(default_factory=list)
    근거출처: list[str] = Field(default_factory=list)
    감사로그요약: str = ""
    면책문구: str = "본 결과는 법률 자문이 아닌 정보 분석 참고용입니다."
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─── 에이전트 진행 상황 ───────────────────
class AgentProgress(BaseModel):
    """에이전트 진행 상황"""
    agent_name: str
    role: str
    status: AgentStatus = AgentStatus.PENDING
    message: str = ""


# ─── 감사 로그 ────────────────────────────
class AuditLogEntry(BaseModel):
    """감사 로그 항목"""
    log_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tenant_id: str
    analysis_id: str = ""
    action: str
    details: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─── 헬스체크 ─────────────────────────────
class HealthResponse(BaseModel):
    """헬스체크 응답"""
    status: str = "정상"
    version: str = "1.0.0"
    message: str = "PwC 스타일 Enterprise Legal Intelligence Platform이 정상 작동 중입니다."
