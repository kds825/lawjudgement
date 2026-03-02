"""
RAG (Retrieval-Augmented Generation) 서비스
- ChromaDB 기반 벡터 검색
- 오프라인 동작 지원
"""
from __future__ import annotations

import hashlib
import logging
from typing import Any

from config import settings

logger = logging.getLogger(__name__)


class RAGService:
    """ChromaDB 기반 RAG 서비스"""

    def __init__(self) -> None:
        self._client = None
        self._collections: dict[str, Any] = {}

    def _get_client(self) -> Any:
        """ChromaDB 클라이언트 초기화 (지연 로딩)"""
        if self._client is None:
            try:
                import chromadb
                from chromadb.config import Settings as ChromaSettings

                self._client = chromadb.Client(
                    ChromaSettings(
                        anonymized_telemetry=False,
                        is_persistent=True,
                        persist_directory=settings.CHROMA_PERSIST_DIR,
                    )
                )
            except ImportError:
                logger.warning(
                    "ChromaDB를 사용할 수 없습니다. 단순 텍스트 검색으로 대체합니다."
                )
                self._client = None
            except Exception as e:
                logger.warning(f"ChromaDB 초기화 실패: {e}. 단순 텍스트 검색으로 대체합니다.")
                self._client = None
        return self._client

    def _get_collection(self, tenant_id: str) -> Any:
        """테넌트별 컬렉션 반환"""
        collection_name = f"tenant_{tenant_id.replace('-', '_')[:50]}"
        if collection_name not in self._collections:
            client = self._get_client()
            if client is not None:
                try:
                    self._collections[collection_name] = client.get_or_create_collection(
                        name=collection_name,
                        metadata={"tenant_id": tenant_id},
                    )
                except Exception as e:
                    logger.warning(f"컬렉션 생성 실패: {e}")
                    return None
            else:
                return None
        return self._collections.get(collection_name)

    def ingest_document(
        self,
        tenant_id: str,
        doc_id: str,
        title: str,
        content: str,
        doc_type: str = "일반",
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """문서를 벡터 DB에 색인"""
        collection = self._get_collection(tenant_id)
        if collection is None:
            logger.info(f"[폴백] 문서 '{title}' 색인을 건너뜁니다 (벡터DB 미사용)")
            return True

        try:
            # 문서를 청크로 분할
            chunks = self._split_text(content, chunk_size=500, overlap=50)
            ids = []
            documents = []
            metadatas = []

            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{i}"
                ids.append(chunk_id)
                documents.append(chunk)
                metadatas.append({
                    "doc_id": doc_id,
                    "title": title,
                    "doc_type": doc_type,
                    "chunk_index": i,
                    "tenant_id": tenant_id,
                    **(metadata or {}),
                })

            collection.add(ids=ids, documents=documents, metadatas=metadatas)
            logger.info(f"문서 '{title}' 색인 완료: {len(chunks)}개 청크")
            return True
        except Exception as e:
            logger.error(f"문서 색인 실패: {e}")
            return False

    def search(
        self,
        tenant_id: str,
        query: str,
        n_results: int = 5,
    ) -> list[dict[str, Any]]:
        """벡터 검색 수행"""
        collection = self._get_collection(tenant_id)
        if collection is None:
            return self._fallback_search(query)

        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
            )

            search_results = []
            if results and results["documents"]:
                for i, doc in enumerate(results["documents"][0]):
                    meta = results["metadatas"][0][i] if results["metadatas"] else {}
                    distance = results["distances"][0][i] if results["distances"] else 0.0
                    search_results.append({
                        "content": doc,
                        "metadata": meta,
                        "relevance_score": max(0, 1 - distance),
                        "source": f"[검색 출처: {meta.get('title', '알 수 없음')}]",
                    })
            return search_results
        except Exception as e:
            logger.warning(f"벡터 검색 실패: {e}")
            return self._fallback_search(query)

    def _fallback_search(self, query: str) -> list[dict[str, Any]]:
        """벡터DB 미사용 시 폴백 검색 결과"""
        return [
            {
                "content": f"'{query}'에 대한 관련 법률 정보 검색 결과입니다. [가정: 외부 검색 stub]",
                "metadata": {"source": "폴백 검색"},
                "relevance_score": 0.5,
                "source": "[검색 출처: 시스템 폴백 검색 (외부 검색 stub)]",
            }
        ]

    @staticmethod
    def _split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """텍스트를 청크로 분할"""
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - overlap
        return chunks


# 싱글톤 인스턴스
rag_service = RAGService()
