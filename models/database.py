"""
SQLite 기반 데이터베이스 관리
- 테넌트, 분석 결과, 감사 로그 저장
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from config import settings
from models.schemas import AnalysisResult, AuditLogEntry, TenantResponse


def _get_connection() -> sqlite3.Connection:
    """데이터베이스 연결 반환"""
    db_path = Path(settings.DATABASE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_database() -> None:
    """데이터베이스 테이블 초기화"""
    conn = _get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tenants (
                tenant_id TEXT PRIMARY KEY,
                tenant_name TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analyses (
                analysis_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id)
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                analysis_id TEXT DEFAULT '',
                action TEXT NOT NULL,
                details TEXT DEFAULT '',
                timestamp TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id)
            );

            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                doc_type TEXT DEFAULT '일반',
                metadata_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id)
            );
        """)
        conn.commit()
    finally:
        conn.close()


# ─── 테넌트 CRUD ─────────────────────────
def create_tenant(tenant_name: str, description: str = "") -> TenantResponse:
    """테넌트 생성"""
    tenant = TenantResponse(tenant_name=tenant_name, description=description)
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO tenants (tenant_id, tenant_name, description, created_at) VALUES (?, ?, ?, ?)",
            (tenant.tenant_id, tenant.tenant_name, tenant.description, tenant.created_at),
        )
        conn.commit()
    finally:
        conn.close()
    return tenant


def get_tenant(tenant_id: str) -> TenantResponse | None:
    """테넌트 조회"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM tenants WHERE tenant_id = ?", (tenant_id,)
        ).fetchone()
        if row:
            return TenantResponse(
                tenant_id=row["tenant_id"],
                tenant_name=row["tenant_name"],
                description=row["description"],
                created_at=row["created_at"],
            )
        return None
    finally:
        conn.close()


def tenant_exists(tenant_id: str) -> bool:
    """테넌트 존재 여부 확인"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT 1 FROM tenants WHERE tenant_id = ?", (tenant_id,)
        ).fetchone()
        return row is not None
    finally:
        conn.close()


# ─── 분석 결과 CRUD ──────────────────────
def save_analysis(result: AnalysisResult) -> None:
    """분석 결과 저장"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO analyses (analysis_id, tenant_id, result_json, created_at) VALUES (?, ?, ?, ?)",
            (
                result.analysis_id,
                result.tenant_id,
                json.dumps(result.model_dump(), ensure_ascii=False),
                result.created_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_analysis(analysis_id: str) -> AnalysisResult | None:
    """분석 결과 조회"""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT result_json FROM analyses WHERE analysis_id = ?",
            (analysis_id,),
        ).fetchone()
        if row:
            return AnalysisResult.model_validate_json(row["result_json"])
        return None
    finally:
        conn.close()


# ─── 감사 로그 ────────────────────────────
def save_audit_log(entry: AuditLogEntry) -> None:
    """감사 로그 저장"""
    if not settings.AUDIT_LOG_ENABLED:
        return
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO audit_logs (log_id, tenant_id, analysis_id, action, details, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            (
                entry.log_id,
                entry.tenant_id,
                entry.analysis_id,
                entry.action,
                entry.details,
                entry.timestamp,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_audit_logs(tenant_id: str, limit: int = 100) -> list[AuditLogEntry]:
    """감사 로그 조회"""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE tenant_id = ? ORDER BY timestamp DESC LIMIT ?",
            (tenant_id, limit),
        ).fetchall()
        return [
            AuditLogEntry(
                log_id=row["log_id"],
                tenant_id=row["tenant_id"],
                analysis_id=row["analysis_id"],
                action=row["action"],
                details=row["details"],
                timestamp=row["timestamp"],
            )
            for row in rows
        ]
    finally:
        conn.close()


# ─── 문서 CRUD ────────────────────────────
def save_document(
    tenant_id: str,
    doc_id: str,
    title: str,
    content: str,
    doc_type: str = "일반",
    metadata: dict | None = None,
) -> None:
    """문서 저장"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO documents (doc_id, tenant_id, title, content, doc_type, metadata_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                doc_id,
                tenant_id,
                title,
                content,
                doc_type,
                json.dumps(metadata or {}, ensure_ascii=False),
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


# 애플리케이션 시작 시 초기화
init_database()
