"""
FastAPI 메인 애플리케이션
- PwC 스타일 Enterprise Legal Intelligence Platform
"""
from __future__ import annotations

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent))

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from models.database import init_database, save_analysis, get_analysis
from models.schemas import (
    AnalysisResult,
    CaseInput,
    HealthResponse,
    IngestDocsRequest,
    IngestDocsResponse,
    TenantCreateRequest,
    TenantResponse,
)
from agents.orchestrator import AgentOrchestrator
from services.audit_service import audit_service
from services.rag_service import rag_service
from services.tenant_service import tenant_service
from models.database import save_document

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(application: FastAPI):
    """애플리케이션 라이프사이클 관리"""
    init_database()
    logger.info("플랫폼이 시작되었습니다.")
    yield
    logger.info("플랫폼이 종료되었습니다.")


# FastAPI 앱 생성
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="PwC 스타일 Enterprise Legal/Deal Intelligence Platform MVP",
    lifespan=lifespan,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── 엔드포인트 ───────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["시스템"])
async def health_check() -> HealthResponse:
    """헬스체크 엔드포인트"""
    return HealthResponse(version=settings.APP_VERSION)


@app.post("/tenant/create", response_model=TenantResponse, tags=["테넌트"])
async def create_tenant(request: TenantCreateRequest) -> TenantResponse:
    """테넌트 생성"""
    tenant = tenant_service.create(request)
    return tenant


@app.post("/ingest_docs", response_model=IngestDocsResponse, tags=["문서"])
async def ingest_docs(request: IngestDocsRequest) -> IngestDocsResponse:
    """문서 수집 및 색인"""
    # 테넌트 확인/자동 생성
    tenant_service.ensure_exists(request.tenant_id)

    doc_ids = []
    for doc in request.documents:
        # DB에 문서 저장
        save_document(
            tenant_id=request.tenant_id,
            doc_id=doc.doc_id,
            title=doc.title,
            content=doc.content,
            doc_type=doc.doc_type,
            metadata=doc.metadata,
        )

        # RAG 색인
        rag_service.ingest_document(
            tenant_id=request.tenant_id,
            doc_id=doc.doc_id,
            title=doc.title,
            content=doc.content,
            doc_type=doc.doc_type,
            metadata=doc.metadata,
        )
        doc_ids.append(doc.doc_id)

    # 감사 로그
    audit_service.log_document_ingest(request.tenant_id, len(doc_ids))

    return IngestDocsResponse(
        tenant_id=request.tenant_id,
        ingested_count=len(doc_ids),
        doc_ids=doc_ids,
    )


@app.post("/analyze_case", response_model=AnalysisResult, tags=["분석"])
async def analyze_case(case_input: CaseInput) -> AnalysisResult:
    """사건 분석 수행"""
    # 테넌트 확인/자동 생성
    tenant_service.ensure_exists(case_input.tenant_id)

    # 오케스트레이터 실행
    orchestrator = AgentOrchestrator()
    result = await orchestrator.analyze_case(case_input)

    # 결과 저장
    save_analysis(result)

    return result


@app.get("/analysis/{analysis_id}", response_model=AnalysisResult, tags=["분석"])
async def get_analysis_result(analysis_id: str) -> AnalysisResult:
    """분석 결과 조회"""
    result = get_analysis(analysis_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"분석 결과를 찾을 수 없습니다: {analysis_id}",
        )
    return result


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=settings.API_PORT,
        reload=False,
        timeout_keep_alive=300,
    )
