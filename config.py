"""
플랫폼 전역 설정 모듈
"""
from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """애플리케이션 설정"""

    # 기본 설정
    APP_NAME: str = "PwC 스타일 법률 검토 자동생성 시스템"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 서버 설정
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8100
    STREAMLIT_PORT: int = 8501

    # LLM 설정 — .env에서 3개만 바꾸면 프로바이더 즉시 전환
    LLM_API_KEY: str = "ollama"
    LLM_MODEL: str = "llama3.1:8b"
    LLM_BASE_URL: str = "http://localhost:11434/v1"
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.3

    # RAG 설정
    CHROMA_PERSIST_DIR: str = str(Path(__file__).parent / "data" / "chroma_db")
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # 데이터베이스 설정
    DATABASE_PATH: str = str(Path(__file__).parent / "data" / "platform.db")

    # 감사 로그 설정
    AUDIT_LOG_ENABLED: bool = True

    # 면책 문구
    DISCLAIMER: str = "본 결과는 법률 자문이 아닌 정보 분석 참고용입니다."

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
