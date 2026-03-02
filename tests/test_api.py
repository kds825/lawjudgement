"""
API 엔드포인트 테스트
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    """테스트 클라이언트"""
    return TestClient(app)


def test_health_check(client):
    """헬스체크 테스트"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "정상"
    assert "version" in data


def test_create_tenant(client):
    """테넌트 생성 테스트"""
    response = client.post(
        "/tenant/create",
        json={
            "tenant_name": "테스트 테넌트",
            "description": "테스트용 테넌트입니다.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "tenant_id" in data
    assert data["tenant_name"] == "테스트 테넌트"


def test_ingest_docs(client):
    """문서 수집 테스트"""
    # 먼저 테넌트 생성
    tenant_resp = client.post(
        "/tenant/create",
        json={"tenant_name": "문서 테스트 테넌트"},
    )
    tenant_id = tenant_resp.json()["tenant_id"]

    response = client.post(
        "/ingest_docs",
        json={
            "tenant_id": tenant_id,
            "documents": [
                {
                    "title": "테스트 문서",
                    "content": "이것은 테스트 문서의 내용입니다.",
                    "doc_type": "계약서",
                }
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_count"] == 1


def test_analyze_case(client):
    """사건 분석 테스트"""
    # 샘플 데이터로 테스트
    sample_path = Path(__file__).parent.parent / "data" / "sample_case.json"
    with open(sample_path, encoding="utf-8") as f:
        case_data = json.load(f)

    response = client.post("/analyze_case", json=case_data)
    assert response.status_code == 200

    data = response.json()
    assert "analysis_id" in data
    assert "사건요약" in data
    assert "핵심쟁점" in data
    assert "원고논리" in data
    assert "피고논리" in data
    assert "주요반박구조" in data
    assert "판사중립정리" in data
    assert "승소가능성평가" in data
    assert "리스크점수" in data
    assert "추가필요증거" in data
    assert "근거출처" in data
    assert "면책문구" in data
    assert data["면책문구"] == "본 결과는 법률 자문이 아닌 정보 분석 참고용입니다."

    # 분석 결과 조회 테스트
    analysis_id = data["analysis_id"]
    get_response = client.get(f"/analysis/{analysis_id}")
    assert get_response.status_code == 200
    assert get_response.json()["analysis_id"] == analysis_id


def test_analysis_not_found(client):
    """존재하지 않는 분석 결과 조회 테스트"""
    response = client.get("/analysis/nonexistent-id")
    assert response.status_code == 404
