"""
감사 로그 서비스
- 모든 요청/응답 기록
- 분석 결과 추적
"""
from __future__ import annotations

import logging
from datetime import datetime

from config import settings
from models.database import save_audit_log
from models.schemas import AuditLogEntry

logger = logging.getLogger(__name__)


class AuditService:
    """감사 로그 관리 서비스"""

    def log_action(
        self,
        tenant_id: str,
        action: str,
        details: str = "",
        analysis_id: str = "",
    ) -> AuditLogEntry | None:
        """감사 로그 기록"""
        if not settings.AUDIT_LOG_ENABLED:
            return None

        entry = AuditLogEntry(
            tenant_id=tenant_id,
            analysis_id=analysis_id,
            action=action,
            details=details,
        )

        try:
            save_audit_log(entry)
            logger.info(f"[감사로그] {action} - 테넌트: {tenant_id}")
        except Exception as e:
            logger.error(f"감사 로그 저장 실패: {e}")

        return entry

    def log_analysis_request(self, tenant_id: str, case_title: str) -> AuditLogEntry | None:
        """사건 분석 요청 로그"""
        return self.log_action(
            tenant_id=tenant_id,
            action="사건 분석 요청",
            details=f"사건명: {case_title}",
        )

    def log_analysis_complete(
        self, tenant_id: str, analysis_id: str, case_title: str
    ) -> AuditLogEntry | None:
        """사건 분석 완료 로그"""
        return self.log_action(
            tenant_id=tenant_id,
            action="사건 분석 완료",
            details=f"사건명: {case_title}, 분석 ID: {analysis_id}",
            analysis_id=analysis_id,
        )

    def log_document_ingest(
        self, tenant_id: str, doc_count: int
    ) -> AuditLogEntry | None:
        """문서 수집 로그"""
        return self.log_action(
            tenant_id=tenant_id,
            action="문서 수집",
            details=f"수집 문서 수: {doc_count}",
        )

    def log_tenant_created(self, tenant_id: str, tenant_name: str) -> AuditLogEntry | None:
        """테넌트 생성 로그"""
        return self.log_action(
            tenant_id=tenant_id,
            action="테넌트 생성",
            details=f"테넌트명: {tenant_name}",
        )

    def get_summary(self, tenant_id: str, analysis_id: str = "") -> str:
        """감사 로그 요약 생성"""
        from models.database import get_audit_logs

        logs = get_audit_logs(tenant_id, limit=20)
        if analysis_id:
            logs = [log for log in logs if log.analysis_id == analysis_id or not log.analysis_id]

        if not logs:
            return "감사 로그 없음"

        summary_parts = []
        for log in logs[:10]:
            summary_parts.append(f"[{log.timestamp}] {log.action}: {log.details}")

        return "\n".join(summary_parts)


# 싱글톤 인스턴스
audit_service = AuditService()
