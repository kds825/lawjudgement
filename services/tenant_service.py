"""
테넌트 관리 서비스
- 멀티테넌트 분리
- 테넌트 CRUD
"""
from __future__ import annotations

import logging

from models.database import create_tenant, get_tenant, tenant_exists
from models.schemas import TenantCreateRequest, TenantResponse
from services.audit_service import audit_service

logger = logging.getLogger(__name__)


class TenantService:
    """테넌트 관리 서비스"""

    def create(self, request: TenantCreateRequest) -> TenantResponse:
        """새 테넌트 생성"""
        tenant = create_tenant(
            tenant_name=request.tenant_name,
            description=request.description,
        )
        audit_service.log_tenant_created(tenant.tenant_id, tenant.tenant_name)
        logger.info(f"테넌트 생성됨: {tenant.tenant_id} ({tenant.tenant_name})")
        return tenant

    def get(self, tenant_id: str) -> TenantResponse | None:
        """테넌트 조회"""
        return get_tenant(tenant_id)

    def exists(self, tenant_id: str) -> bool:
        """테넌트 존재 확인"""
        return tenant_exists(tenant_id)

    def ensure_exists(self, tenant_id: str) -> bool:
        """테넌트가 없으면 자동 생성"""
        if not self.exists(tenant_id):
            self.create(
                TenantCreateRequest(
                    tenant_name=f"자동 생성 테넌트 ({tenant_id[:8]})",
                    description="시스템에 의해 자동 생성된 테넌트입니다.",
                )
            )
            return False
        return True


# 싱글톤 인스턴스
tenant_service = TenantService()
