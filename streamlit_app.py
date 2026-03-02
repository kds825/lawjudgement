"""
Streamlit 웹 UI - PwC 스타일 Enterprise Legal Intelligence Platform
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import json
import time
import uuid

import httpx
import streamlit as st

from config import settings
from services.file_service import file_service

# ─── 페이지 설정 ──────────────────────────
st.set_page_config(
    page_title="PwC | 법률 검토 자동생성 시스템",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── API 기본 URL ─────────────────────────
API_BASE = f"http://localhost:{settings.API_PORT}"


# ─── PwC 스타일 CSS ──────────────────────
def inject_pwc_styles() -> None:
    """PwC 브랜드 스타일 CSS 주입"""
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;600;700&display=swap');

    /* ─── 전역 스타일 ─── */
    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif !important;
    }

    .stApp {
        background-color: #F8F9FA;
    }

    /* 기본 Streamlit 헤더 숨김 */
    header[data-testid="stHeader"] {
        background-color: transparent;
    }

    /* ─── PwC 헤더 ─── */
    .pwc-header {
        background: #FFFFFF;
        padding: 20px 40px;
        border-bottom: 4px solid;
        border-image: linear-gradient(90deg, #FFB600, #EB8C00, #D04A02, #DB536A, #E0301E) 1;
        margin: -1rem -1rem 0 -1rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .pwc-logo {
        font-size: 32px;
        font-weight: 700;
        color: #2D2D2D;
        letter-spacing: -1px;
    }

    .pwc-logo-accent {
        background: linear-gradient(90deg, #FFB600, #EB8C00, #D04A02);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    .pwc-header-title {
        font-size: 18px;
        font-weight: 600;
        color: #2D2D2D;
        margin-top: 4px;
    }

    .pwc-header-subtitle {
        font-size: 13px;
        font-weight: 400;
        color: #6B7280;
        margin-top: 2px;
    }

    /* ─── 스텝 인디케이터 ─── */
    .pwc-step-indicator {
        display: flex;
        gap: 0;
        margin: 24px 0;
        background: #FFFFFF;
        border-radius: 4px;
        overflow: hidden;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    .pwc-step {
        flex: 1;
        padding: 14px 20px;
        text-align: center;
        font-size: 13px;
        font-weight: 500;
        color: #2D2D2D;
        background: #F3F4F6;
        border-right: 1px solid #E5E7EB;
        cursor: pointer;
        transition: all 0.2s;
    }

    .pwc-step:last-child {
        border-right: none;
    }

    .pwc-step.completed {
        background: #F9FAFB;
        color: #6B7280;
    }

    .pwc-step.completed::before {
        content: '✓ ';
        color: #28A745;
    }

    .pwc-step.active {
        background: linear-gradient(90deg, #FFB600, #EB8C00, #D04A02, #DB536A, #E0301E);
        color: #FFFFFF;
        font-weight: 600;
    }

    /* ─── 카드 컨테이너 ─── */
    .pwc-card {
        background: #FFFFFF;
        border-radius: 4px;
        padding: 28px;
        margin-bottom: 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    .pwc-card-header {
        background: #2D2D2D;
        color: #FFFFFF;
        padding: 12px 20px;
        border-radius: 4px 4px 0 0;
        margin: -28px -28px 20px -28px;
        font-size: 15px;
        font-weight: 600;
    }

    /* ─── 섹션 헤더 ─── */
    .pwc-section-title {
        font-size: 18px;
        font-weight: 700;
        color: #2D2D2D;
        margin-bottom: 16px;
        padding-bottom: 8px;
        border-bottom: 2px solid #D04A02;
    }

    .pwc-section-subtitle {
        font-size: 14px;
        font-weight: 500;
        color: #6B7280;
        margin-bottom: 12px;
    }

    /* ─── 진행 상황 ─── */
    .pwc-agent-item {
        display: flex;
        align-items: center;
        padding: 10px 16px;
        margin-bottom: 6px;
        background: #F9FAFB;
        border-radius: 4px;
        font-size: 14px;
    }

    .pwc-agent-status-done {
        color: #28A745;
        font-weight: 600;
        margin-right: 10px;
    }

    .pwc-agent-status-running {
        color: #EB8C00;
        font-weight: 600;
        margin-right: 10px;
    }

    .pwc-agent-status-pending {
        color: #9CA3AF;
        font-weight: 600;
        margin-right: 10px;
    }

    .pwc-agent-name {
        font-weight: 500;
        color: #2D2D2D;
    }

    .pwc-agent-role {
        color: #6B7280;
        margin-left: 8px;
    }

    /* ─── 프로그레스 바 ─── */
    .pwc-progress-container {
        margin: 20px 0;
    }

    .pwc-progress-bar-bg {
        background: #E5E7EB;
        border-radius: 4px;
        height: 8px;
        overflow: hidden;
    }

    .pwc-progress-bar-fill {
        height: 100%;
        border-radius: 4px;
        background: linear-gradient(90deg, #FFB600, #EB8C00, #D04A02, #DB536A, #E0301E);
        transition: width 0.5s ease;
    }

    .pwc-progress-text {
        font-size: 13px;
        color: #6B7280;
        margin-bottom: 6px;
    }

    /* ─── 버튼 ─── */
    .pwc-btn-primary {
        background: linear-gradient(90deg, #D04A02, #E0301E) !important;
        color: #FFFFFF !important;
        border: none !important;
        padding: 10px 28px !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        cursor: pointer !important;
        transition: opacity 0.2s !important;
    }

    .pwc-btn-primary:hover {
        opacity: 0.9 !important;
    }

    .pwc-btn-outline {
        background: transparent !important;
        color: #2D2D2D !important;
        border: 2px solid #2D2D2D !important;
        padding: 10px 28px !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        cursor: pointer !important;
    }

    /* ─── 보고서 모드 카드 ─── */
    .pwc-mode-card {
        border: 2px solid #E5E7EB;
        border-radius: 4px;
        padding: 16px;
        margin-bottom: 8px;
        cursor: pointer;
        transition: all 0.2s;
    }

    .pwc-mode-card.selected {
        border-color: #D04A02;
        background: #FFF7F0;
    }

    .pwc-mode-card-title {
        font-weight: 600;
        color: #2D2D2D;
        font-size: 15px;
    }

    .pwc-mode-card-desc {
        font-size: 13px;
        color: #6B7280;
        margin-top: 4px;
    }

    /* ─── 결과 영역 ─── */
    .pwc-result-section {
        margin-top: 16px;
        padding: 16px;
        background: #F9FAFB;
        border-radius: 4px;
        border-left: 4px solid #D04A02;
    }

    .pwc-result-label {
        font-size: 12px;
        font-weight: 600;
        color: #D04A02;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 6px;
    }

    .pwc-risk-score {
        font-size: 48px;
        font-weight: 700;
        text-align: center;
        padding: 20px;
    }

    .pwc-risk-low { color: #28A745; }
    .pwc-risk-medium { color: #EB8C00; }
    .pwc-risk-high { color: #E0301E; }

    .pwc-disclaimer {
        background: #FFF3CD;
        border: 1px solid #FFB600;
        border-radius: 4px;
        padding: 12px 16px;
        margin-top: 20px;
        font-size: 12px;
        color: #856404;
    }

    /* ─── Streamlit 위젯 오버라이드 ─── */
    .stButton > button {
        border-radius: 4px !important;
        font-family: 'Noto Sans KR', sans-serif !important;
        font-weight: 600 !important;
    }

    div[data-testid="stExpander"] {
        border: 1px solid #E5E7EB !important;
        border-radius: 4px !important;
    }

    .stRadio > div {
        gap: 0.5rem !important;
    }

    /* JSON 입력 영역 */
    .stTextArea textarea {
        font-family: 'Consolas', 'Monaco', monospace !important;
        font-size: 13px !important;
        border-radius: 4px !important;
        border-color: #E5E7EB !important;
    }

    .stTextArea textarea:focus {
        border-color: #D04A02 !important;
        box-shadow: 0 0 0 1px #D04A02 !important;
    }

    /* 탭 스타일 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0 !important;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 4px 4px 0 0 !important;
        font-family: 'Noto Sans KR', sans-serif !important;
    }

    </style>
    """, unsafe_allow_html=True)


# ─── 헤더 컴포넌트 ────────────────────────
def render_header() -> None:
    """PwC 스타일 헤더 렌더링"""
    st.markdown("""
    <div class="pwc-header">
        <div>
            <div class="pwc-logo">
                <span class="pwc-logo-accent">Pw</span>C
            </div>
            <div class="pwc-header-title">법률 검토 자동생성 시스템</div>
            <div class="pwc-header-subtitle">멀티에이전트 기반 법률 분석 보고서를 자동으로 생성합니다</div>
        </div>
        <div style="text-align: right; font-size: 12px; color: #9CA3AF;">
            Legal Intelligence Platform v1.0
        </div>
    </div>
    """, unsafe_allow_html=True)


# ─── 스텝 인디케이터 ──────────────────────
def render_step_indicator(current_step: int) -> None:
    """단계별 탐색 바 렌더링"""
    steps = [
        "1. 사건 입력",
        "2. 증거 문서 수집",
        "3. 분석 에이전트 설정",
        "4. 법률 검토서 생성",
    ]

    step_html = '<div class="pwc-step-indicator">'
    for i, step in enumerate(steps):
        if i + 1 < current_step:
            step_html += f'<div class="pwc-step completed">{step}</div>'
        elif i + 1 == current_step:
            step_html += f'<div class="pwc-step active">{step}</div>'
        else:
            step_html += f'<div class="pwc-step">{step}</div>'
    step_html += '</div>'

    st.markdown(step_html, unsafe_allow_html=True)


# ─── 에이전트 진행 상황 ───────────────────
def render_agent_progress(agents: list[dict]) -> None:
    """에이전트 진행 상황 렌더링"""
    st.markdown('<div class="pwc-section-title">에이전트 진행 상황</div>', unsafe_allow_html=True)

    for agent in agents:
        status = agent.get("status", "대기")
        if status == "완료":
            status_class = "pwc-agent-status-done"
            icon = "✓"
        elif status == "실행 중":
            status_class = "pwc-agent-status-running"
            icon = "⟳"
        else:
            status_class = "pwc-agent-status-pending"
            icon = "○"

        st.markdown(f"""
        <div class="pwc-agent-item">
            <span class="{status_class}">{icon}</span>
            <span class="pwc-agent-name">{agent['name']}</span>
            <span class="pwc-agent-role">({agent['role']})</span>
            <span style="margin-left: auto; font-size: 12px; color: #6B7280;">{status}</span>
        </div>
        """, unsafe_allow_html=True)


# ─── 프로그레스 바 ────────────────────────
def render_progress_bar(progress: int, message: str = "") -> None:
    """PwC 스타일 프로그레스 바"""
    st.markdown(f"""
    <div class="pwc-progress-container">
        <div class="pwc-progress-text">{message}</div>
        <div class="pwc-progress-bar-bg">
            <div class="pwc-progress-bar-fill" style="width: {progress}%;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ─── 리스크 점수 시각화 ───────────────────
def render_risk_score(score: int) -> None:
    """리스크 점수 시각화"""
    if score <= 33:
        risk_class = "pwc-risk-low"
        risk_label = "낮음"
    elif score <= 66:
        risk_class = "pwc-risk-medium"
        risk_label = "보통"
    else:
        risk_class = "pwc-risk-high"
        risk_label = "높음"

    st.markdown(f"""
    <div class="pwc-card" style="text-align: center;">
        <div class="pwc-result-label">리스크 점수</div>
        <div class="pwc-risk-score {risk_class}">{score}</div>
        <div style="font-size: 14px; color: #6B7280;">/ 100 ({risk_label})</div>
    </div>
    """, unsafe_allow_html=True)


# ─── 면책 문구 ────────────────────────────
def render_disclaimer() -> None:
    """면책 문구 렌더링"""
    st.markdown(f"""
    <div class="pwc-disclaimer">
        ⚠️ {settings.DISCLAIMER}
    </div>
    """, unsafe_allow_html=True)


# ─── API 호출 함수 ────────────────────────
def api_call(method: str, endpoint: str, data: dict | None = None) -> dict | None:
    """FastAPI 서버 API 호출"""
    try:
        url = f"{API_BASE}{endpoint}"
        with httpx.Client(timeout=600.0) as client:
            if method == "GET":
                response = client.get(url)
            else:
                response = client.post(url, json=data)

            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API 오류 ({response.status_code}): {response.text}")
                return None
    except httpx.ConnectError:
        st.error(
            "API 서버에 연결할 수 없습니다. "
            f"`python main.py` 명령으로 서버를 먼저 시작해주세요. (포트: {settings.API_PORT})"
        )
        return None
    except Exception as e:
        st.error(f"API 호출 실패: {e}")
        return None


# ─── 파일 처리 헬퍼 ───────────────────────
def process_uploaded_file(uploaded_file) -> dict[str, str]:
    """업로드된 파일에서 텍스트를 추출합니다."""
    file_bytes = uploaded_file.read()
    filename = uploaded_file.name

    # asyncio 이벤트 루프 처리
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                result = pool.submit(
                    asyncio.run, file_service.extract_text(file_bytes, filename)
                ).result()
        else:
            result = asyncio.run(file_service.extract_text(file_bytes, filename))
    except RuntimeError:
        result = asyncio.run(file_service.extract_text(file_bytes, filename))

    return result


def render_file_result(result: dict[str, str], key_prefix: str = "") -> None:
    """파일 처리 결과를 표시합니다."""
    method_label = {
        "text": "텍스트 추출",
        "vision": "Vision AI 추출",
        "hybrid": "하이브리드 추출",
    }.get(result["method"], result["method"])

    col_info1, col_info2, col_info3 = st.columns(3)
    with col_info1:
        st.markdown(f"**파일**: {result['filename']}")
    with col_info2:
        st.markdown(f"**유형**: {result['file_type']}")
    with col_info3:
        st.markdown(f"**추출 방식**: {method_label}")

    if result.get("is_scanned"):
        if result["method"] == "vision":
            st.success("스캔본 감지 → Vision API로 텍스트를 추출했습니다.")
        else:
            st.warning(
                "스캔본으로 보이나 Vision API에 연결할 수 없습니다. "
                ".env 파일에서 Vision 지원 모델(GPT-4o, Gemini 등)로 전환하면 "
                "스캔본 PDF/이미지도 읽을 수 있습니다."
            )

    extracted = result.get("text", "")
    preview = extracted[:500] + ("..." if len(extracted) > 500 else "")
    st.text_area(
        "추출된 텍스트 미리보기",
        value=preview,
        height=150,
        disabled=True,
        key=f"{key_prefix}_preview_{result['filename']}",
    )


# ─── 메인 앱 ──────────────────────────────
def main() -> None:
    """메인 애플리케이션"""
    inject_pwc_styles()
    render_header()

    # 세션 상태 초기화
    if "current_step" not in st.session_state:
        st.session_state.current_step = 1
    if "analysis_result" not in st.session_state:
        st.session_state.analysis_result = None
    if "tenant_id" not in st.session_state:
        st.session_state.tenant_id = "sample-tenant-001"
    if "case_data" not in st.session_state:
        st.session_state.case_data = None
    if "report_mode" not in st.session_state:
        st.session_state.report_mode = "법률 검토 메모"

    render_step_indicator(st.session_state.current_step)

    # ─── Step 1: 사건 입력 ───
    if st.session_state.current_step == 1:
        st.markdown('<div class="pwc-card">', unsafe_allow_html=True)
        st.markdown('<div class="pwc-card-header">사건 정보 입력</div>', unsafe_allow_html=True)

        # 테넌트 ID (축소)
        with st.expander("고급 설정", expanded=False):
            tenant_id = st.text_input(
                "테넌트 ID",
                value=st.session_state.tenant_id,
                help="멀티테넌트 분리를 위한 식별자입니다.",
            )
            st.session_state.tenant_id = tenant_id

        # ─── 내 입장 선택 ───
        st.markdown('<div class="pwc-section-title">내 입장</div>', unsafe_allow_html=True)
        user_role = st.radio(
            "이 사건에서 귀하의 입장을 선택하세요",
            ["원고 (청구하는 측)", "피고 (방어하는 측)", "제3자 / 자문 (중립)"],
            index=["원고 (청구하는 측)", "피고 (방어하는 측)", "제3자 / 자문 (중립)"].index(
                st.session_state.get("user_role", "원고 (청구하는 측)")
            ),
            horizontal=True,
            key="step1_user_role",
        )

        # ─── 사건 제목 ───
        st.markdown('<div class="pwc-section-title">사건 개요</div>', unsafe_allow_html=True)
        case_title = st.text_input(
            "사건 제목",
            value=st.session_state.get("case_title", ""),
            placeholder="예: 소프트웨어 개발 계약 위반 손해배상 청구 사건",
        )

        # ─── 사건 개요 (필수) ───
        case_overview = st.text_area(
            "사건 개요",
            value=st.session_state.get("case_overview", ""),
            height=180,
            placeholder=(
                "사건의 전체적인 배경과 경위를 설명해주세요.\n"
                "예: 2024년 3월 A사와 B사가 ERP 시스템 개발 계약(5억원)을 체결하였으나,\n"
                "B사가 납기(2024.12.31)까지 40%만 완성하여 A사가 계약 해지 및 손해배상을 청구한 사건입니다."
            ),
            help="사건의 배경, 경위, 쟁점이 될 수 있는 사항을 자유롭게 기술하세요.",
        )

        # ─── 사건 관련 파일 업로드 (선택) ───
        st.markdown('<div class="pwc-section-title">관련 문서 첨부 (선택)</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="pwc-section-subtitle">'
            '사건 관련 문서가 있으면 업로드하세요. PDF, DOCX, 이미지 등 모든 형식을 지원합니다. '
            'PDF 스캔본이나 이미지는 Vision AI로 자동 인식합니다.'
            '</div>',
            unsafe_allow_html=True,
        )

        case_files = st.file_uploader(
            "사건 관련 파일",
            type=None,
            accept_multiple_files=True,
            key="step1_case_files",
            label_visibility="collapsed",
        )

        if case_files:
            if "step1_extracted" not in st.session_state:
                st.session_state.step1_extracted = {}
            for uploaded in case_files:
                if uploaded.name not in st.session_state.step1_extracted:
                    with st.spinner(f"'{uploaded.name}' 처리 중..."):
                        result = process_uploaded_file(uploaded)
                        st.session_state.step1_extracted[uploaded.name] = result
            for fname, result in st.session_state.step1_extracted.items():
                with st.expander(f"{result['file_type']} | {fname}", expanded=False):
                    render_file_result(result, key_prefix="step1")

        # ─── 원고/피고 주장 (선택) ───
        with st.expander("원고/피고 주장 입력 (선택 사항)", expanded=False):
            st.markdown(
                '<div class="pwc-section-subtitle">알고 있는 경우에만 입력하세요. 비워두면 AI가 사건 개요에서 추론합니다.</div>',
                unsafe_allow_html=True,
            )
            col_p, col_d = st.columns(2)
            with col_p:
                plaintiff_claims = st.text_area(
                    "원고 주장 (선택)",
                    value=st.session_state.get("plaintiff_claims", ""),
                    height=120,
                    placeholder="원고의 주장을 기술해주세요...",
                )
            with col_d:
                defendant_claims = st.text_area(
                    "피고 주장 (선택)",
                    value=st.session_state.get("defendant_claims", ""),
                    height=120,
                    placeholder="피고의 주장을 기술해주세요...",
                )

        # ─── 다음 단계 ───
        col_prev, col_spacer, col_next = st.columns([1, 4, 1])
        with col_next:
            if st.button("다음 단계 →", use_container_width=True, type="primary", key="step1_next"):
                if not case_title.strip():
                    st.error("사건 제목을 입력해주세요.")
                elif not case_overview.strip():
                    st.error("사건 개요를 입력해주세요.")
                else:
                    # 파일에서 추출한 텍스트도 합산
                    extracted = st.session_state.get("step1_extracted", {})
                    file_text = "\n\n".join(
                        f"[첨부파일: {r['filename']}]\n{r['text']}"
                        for r in extracted.values() if r.get("text")
                    )
                    full_facts = case_overview
                    if file_text:
                        full_facts += "\n\n" + file_text

                    st.session_state.user_role = user_role
                    st.session_state.case_title = case_title
                    st.session_state.case_overview = case_overview
                    st.session_state.facts = full_facts
                    st.session_state.plaintiff_claims = plaintiff_claims
                    st.session_state.defendant_claims = defendant_claims
                    st.session_state.case_data = {
                        "tenant_id": st.session_state.tenant_id,
                        "case_title": case_title,
                        "facts": full_facts,
                        "plaintiff_claims": plaintiff_claims,
                        "defendant_claims": defendant_claims,
                        "evidence_docs": [],
                        "additional_context": f"[의뢰인 입장: {user_role}]",
                    }
                    st.session_state.current_step = 2
                    st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # ─── Step 2: 증거 문서 수집 ───
    elif st.session_state.current_step == 2:
        st.markdown('<div class="pwc-card">', unsafe_allow_html=True)
        st.markdown('<div class="pwc-card-header">증거 문서 수집</div>', unsafe_allow_html=True)

        case = st.session_state.case_data or {}

        # 이전 단계 입력 요약
        with st.expander("사건 입력 요약", expanded=False):
            st.markdown(f"**사건 제목**: {case.get('case_title', '미상')}")
            st.markdown(f"**테넌트 ID**: {case.get('tenant_id', st.session_state.tenant_id)}")
            if case.get("facts"):
                facts_preview = case["facts"][:300] + ("..." if len(case["facts"]) > 300 else "")
                st.markdown(f"**사실관계**: {facts_preview}")

        # ─── 증거 문서 업로드 ───
        st.markdown(
            '<div class="pwc-section-title">증거 문서 업로드</div>'
            '<div class="pwc-section-subtitle">'
            '사건과 관련된 증거 문서를 업로드하세요. 계약서, 판례, 진술서, 이메일, 사진 등 모든 파일을 올릴 수 있습니다.<br>'
            'PDF 스캔본이나 이미지는 Vision AI로 자동 인식합니다. 증거 문서가 없으면 건너뛸 수 있습니다.'
            '</div>',
            unsafe_allow_html=True,
        )

        evidence_files = st.file_uploader(
            "증거 문서 업로드",
            type=None,
            accept_multiple_files=True,
            key="step2_evidence_files",
            help="PDF, DOCX, XLSX, 이미지(JPG/PNG), 텍스트 등 모든 파일을 올릴 수 있습니다.",
        )

        # 증거 문서 유형 선택
        if evidence_files:
            if "step2_extracted" not in st.session_state:
                st.session_state.step2_extracted = {}
            if "step2_doc_types" not in st.session_state:
                st.session_state.step2_doc_types = {}

            # 파일 처리
            for uploaded in evidence_files:
                if uploaded.name not in st.session_state.step2_extracted:
                    with st.spinner(f"'{uploaded.name}' 처리 중..."):
                        result = process_uploaded_file(uploaded)
                        st.session_state.step2_extracted[uploaded.name] = result

            # 결과 표시 및 유형 지정
            st.markdown('<div class="pwc-section-title">업로드된 증거 문서</div>', unsafe_allow_html=True)

            doc_type_options = ["계약서", "판례", "진술서", "업무기록", "이메일", "사진/이미지", "보고서", "기타"]

            for fname, result in st.session_state.step2_extracted.items():
                with st.expander(f"{result['file_type']} | {fname}", expanded=False):
                    # 문서 유형 선택
                    current_type = st.session_state.step2_doc_types.get(fname, "기타")
                    doc_type = st.selectbox(
                        "문서 유형",
                        doc_type_options,
                        index=doc_type_options.index(current_type) if current_type in doc_type_options else len(doc_type_options) - 1,
                        key=f"step2_doctype_{fname}",
                    )
                    st.session_state.step2_doc_types[fname] = doc_type

                    render_file_result(result, key_prefix="step2")

            # 요약 통계
            total_files = len(st.session_state.step2_extracted)
            scanned_count = sum(1 for r in st.session_state.step2_extracted.values() if r.get("is_scanned"))
            vision_count = sum(1 for r in st.session_state.step2_extracted.values() if r.get("method") == "vision")

            st.markdown(f"""
            <div class="pwc-agent-item" style="margin-top: 16px;">
                <span style="font-weight:600; color:#2D2D2D;">총 {total_files}건</span>
                <span style="margin-left:16px; color:#6B7280;">
                    텍스트 추출: {total_files - scanned_count}건 |
                    스캔본 감지: {scanned_count}건 |
                    Vision AI 처리: {vision_count}건
                </span>
            </div>
            """, unsafe_allow_html=True)

        else:
            # 기존에 Step 1에서 가져온 증거 문서가 있을 수 있음
            existing_docs = case.get("evidence_docs", [])
            if existing_docs:
                st.markdown('<div class="pwc-section-title">기존 증거 문서</div>', unsafe_allow_html=True)
                for doc in existing_docs:
                    title = doc.get("title", "제목 없음")
                    doc_type = doc.get("doc_type", "일반")
                    st.markdown(f"""
                    <div class="pwc-agent-item">
                        <span class="pwc-agent-status-done">📄</span>
                        <span class="pwc-agent-name">{title}</span>
                        <span class="pwc-agent-role">[{doc_type}]</span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("증거 문서가 없어도 사건 분석을 진행할 수 있습니다. 파일을 업로드하거나 '다음 단계'로 넘어가세요.")

        # 네비게이션
        col_prev, col_spacer, col_next = st.columns([1, 4, 1])
        with col_prev:
            if st.button("← 이전", use_container_width=True):
                st.session_state.current_step = 1
                st.rerun()
        with col_next:
            if st.button("다음 단계 →", use_container_width=True, type="primary", key="step2_next"):
                # 업로드된 증거 문서를 case_data에 반영
                extracted = st.session_state.get("step2_extracted", {})
                doc_types = st.session_state.get("step2_doc_types", {})

                evidence_docs = list(case.get("evidence_docs", []))
                for fname, result in extracted.items():
                    evidence_docs.append({
                        "title": fname,
                        "content": result.get("text", ""),
                        "doc_type": doc_types.get(fname, "기타"),
                    })

                st.session_state.case_data["evidence_docs"] = evidence_docs
                st.session_state.evidence_docs_data = evidence_docs
                st.session_state.current_step = 3
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # ─── Step 3: 에이전트 설정 ───
    elif st.session_state.current_step == 3:
        st.markdown('<div class="pwc-card">', unsafe_allow_html=True)
        st.markdown('<div class="pwc-card-header">분석 에이전트 설정</div>', unsafe_allow_html=True)

        # 의뢰인 입장 표시
        user_role = st.session_state.get("user_role", "원고 (청구하는 측)")
        role_color = "#D04A02" if "원고" in user_role else "#2D2D2D" if "피고" in user_role else "#6B7280"
        st.markdown(f"""
        <div class="pwc-agent-item" style="border-left: 4px solid {role_color};">
            <span style="font-weight:600; color:{role_color};">의뢰인 입장:</span>
            <span style="margin-left:8px;">{user_role}</span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("")

        # ─── 분석 에이전트 목록 (실제 작업 내용 표시) ───
        st.markdown('<div class="pwc-section-title">분석 에이전트</div>', unsafe_allow_html=True)

        case = st.session_state.case_data or {}
        evidence_count = len(case.get("evidence_docs", []))
        has_plaintiff = bool(case.get("plaintiff_claims", "").strip())
        has_defendant = bool(case.get("defendant_claims", "").strip())
        facts_len = len(case.get("facts", ""))

        agents_detail = [
            {
                "name": "ResearchAgent",
                "role": "리서치 (근거 추출)",
                "tasks": [
                    f"사건 개요 텍스트 분석 ({facts_len}자)",
                    f"증거 문서 {evidence_count}건 RAG 벡터 검색" if evidence_count > 0 else "증거 문서 없음 → 폴백 검색 사용",
                    "추가 필요 증거 제안",
                ],
            },
            {
                "name": "JudgeAgent",
                "role": "판사 (중립 분석)",
                "tasks": [
                    "사실관계 기반 중립 분석 생성",
                    "핵심 쟁점 추출 (최대 10건)",
                    "사건 요약 생성",
                ],
            },
            {
                "name": "PlaintiffAgent",
                "role": "원고 대리인",
                "tasks": [
                    f"원고 주장 기반 논리 구성" if has_plaintiff else "사건 개요에서 원고 논리 추론",
                    "법적 근거 및 판례 매칭",
                ],
            },
            {
                "name": "DefendantAgent",
                "role": "피고 대리인",
                "tasks": [
                    f"피고 주장 기반 논리 구성" if has_defendant else "사건 개요에서 피고 논리 추론",
                    "항변 및 반박 근거 구성",
                ],
            },
            {
                "name": "RiskScoringModule",
                "role": "리스크 평가",
                "tasks": [
                    "리스크 점수 산정 (0~100)",
                    "원고/피고 승소 가능성 평가",
                    "상호 반박 구조 생성",
                ],
            },
        ]

        for agent in agents_detail:
            st.markdown(f"""
            <div class="pwc-agent-item" style="flex-direction:column; align-items:flex-start; padding:12px;">
                <div style="display:flex; align-items:center; width:100%;">
                    <span class="pwc-agent-status-pending">○</span>
                    <span class="pwc-agent-name">{agent['name']}</span>
                    <span class="pwc-agent-role">({agent['role']})</span>
                    <span style="margin-left:auto; font-size:12px; color:#6B7280;">대기</span>
                </div>
                <div style="margin-left:28px; margin-top:4px;">
                    {''.join(f'<div style="font-size:12px; color:#6B7280; margin-top:2px;">→ {t}</div>' for t in agent['tasks'])}
                </div>
            </div>
            """, unsafe_allow_html=True)

        # ─── 리서치 소스 (실제 상태 확인) ───
        st.markdown("")
        st.markdown('<div class="pwc-section-title">리서치 소스</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="pwc-section-subtitle">ResearchAgent가 분석에 활용하는 정보 소스입니다.</div>',
            unsafe_allow_html=True,
        )

        # 실제 상태 확인
        chroma_available = False
        chroma_status = "미설치"
        try:
            import chromadb
            chroma_available = True
            chroma_status = "설치됨"
        except ImportError:
            pass

        llm_model = settings.LLM_MODEL
        llm_base = settings.LLM_BASE_URL
        if "localhost" in llm_base or "127.0.0.1" in llm_base:
            llm_status = f"로컬 AI ({llm_model})"
        else:
            llm_status = f"클라우드 API ({llm_model})"

        evidence_docs = case.get("evidence_docs", [])
        total_evidence_chars = sum(len(d.get("content", "")) for d in evidence_docs)

        sources = [
            {
                "name": "업로드 문서 (RAG 벡터 검색)",
                "desc": f"증거 문서 {evidence_count}건 ({total_evidence_chars:,}자) → ChromaDB 벡터 색인 후 유사도 검색" if evidence_count > 0 else "업로드된 증거 문서 없음 → 폴백 텍스트 검색 사용",
                "icon": "📄",
                "active": evidence_count > 0,
                "detail": f"ChromaDB: {chroma_status}",
            },
            {
                "name": "사건 개요 직접 분석",
                "desc": f"입력된 사건 개요 ({facts_len:,}자)에서 핵심 사실관계, 당사자, 쟁점을 추출합니다.",
                "icon": "🔍",
                "active": facts_len > 0,
                "detail": f"원고 주장: {'있음' if has_plaintiff else '미입력 (AI 추론)'} | 피고 주장: {'있음' if has_defendant else '미입력 (AI 추론)'}",
            },
            {
                "name": "LLM 법률 지식",
                "desc": "LLM이 학습한 민법, 상법, 계약법 등 법률 지식을 활용하여 법적 논리를 구성합니다.",
                "icon": "📚",
                "active": True,
                "detail": f"LLM: {llm_status}",
            },
            {
                "name": "판례 데이터베이스",
                "desc": f"LLM({llm_model}) 학습 데이터에 포함된 판례 지식을 활용합니다.",
                "icon": "⚖️",
                "active": True,
                "detail": f"모델: {llm_model} | {llm_status}",
            },
        ]

        for src in sources:
            active_style = "" if src["active"] else "opacity: 0.5;"
            badge = "활성" if src["active"] else "비활성"
            badge_color = "#28A745" if src["active"] else "#9CA3AF"
            st.markdown(f"""
            <div class="pwc-agent-item" style="{active_style}">
                <span style="font-size:18px; margin-right:10px;">{src['icon']}</span>
                <div style="flex:1;">
                    <span class="pwc-agent-name">{src['name']}</span>
                    <div style="font-size:12px; color:#6B7280; margin-top:2px;">{src['desc']}</div>
                    <div style="font-size:11px; color:#9CA3AF; margin-top:1px;">{src['detail']}</div>
                </div>
                <span style="font-size:11px; color:{badge_color}; font-weight:600;">{badge}</span>
            </div>
            """, unsafe_allow_html=True)

        # ─── 검토서 모드 선택 (카드 클릭) ───
        st.markdown("")
        st.markdown('<div class="pwc-section-title">검토서 모드 선택</div>', unsafe_allow_html=True)

        modes = [
            ("법률 검토 메모", "핵심 쟁점, 각 입장별 분석, 리스크 평가, 권고사항을 포함하는 간결한 검토 메모입니다."),
            ("상세 법률 분석", "판사/원고/피고 각 관점의 상세 분석, 근거 추적, 반박 구조를 포함하는 전체 보고서입니다."),
            ("경영진 요약", "경영진 보고용 1~2페이지 요약본입니다. 핵심 결론과 리스크 점수 위주로 구성됩니다."),
        ]

        mode_cols = st.columns(len(modes))
        for idx, (mode_name, mode_desc) in enumerate(modes):
            with mode_cols[idx]:
                selected = st.session_state.report_mode == mode_name
                if st.button(
                    f"{'◉' if selected else '○'}  {mode_name}",
                    key=f"mode_btn_{idx}",
                    use_container_width=True,
                    type="primary" if selected else "secondary",
                ):
                    st.session_state.report_mode = mode_name
                    st.rerun()
                st.caption(mode_desc)

        col_prev, col_spacer, col_next = st.columns([1, 4, 1])
        with col_prev:
            if st.button("← 이전", use_container_width=True):
                st.session_state.current_step = 2
                st.rerun()
        with col_next:
            if st.button("법률 검토서 생성 →", use_container_width=True, type="primary"):
                st.session_state.current_step = 4
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # ─── Step 4: 보고서 생성 ───
    elif st.session_state.current_step == 4:
        st.markdown('<div class="pwc-card">', unsafe_allow_html=True)
        st.markdown('<div class="pwc-card-header">법률 검토서 생성</div>', unsafe_allow_html=True)

        case = st.session_state.case_data or {}

        # 입력 요약
        with st.expander("입력 요약", expanded=False):
            st.markdown(f"**사건 제목**: {case.get('case_title', '미상')}")
            st.markdown(f"**검토서 모드**: {st.session_state.report_mode}")
            st.markdown(f"**테넌트 ID**: {case.get('tenant_id', st.session_state.tenant_id)}")

        # 분석 실행
        if st.session_state.analysis_result is None:
            agents_status = [
                {"name": "ResearchAgent", "role": "리서치 (근거 추출)", "status": "대기",
                 "doing": "증거 문서 검색 및 근거 추출 중..."},
                {"name": "JudgeAgent", "role": "판사 (중립 분석)", "status": "대기",
                 "doing": "사실관계 기반 중립 분석 생성 중..."},
                {"name": "PlaintiffAgent", "role": "원고 대리인", "status": "대기",
                 "doing": "원고 논리 구조 구성 중..."},
                {"name": "DefendantAgent", "role": "피고 대리인", "status": "대기",
                 "doing": "피고 논리 및 항변 구성 중..."},
                {"name": "RiskScoringModule", "role": "리스크 평가", "status": "대기",
                 "doing": "리스크 점수 및 승소 가능성 산정 중..."},
            ]

            progress_placeholder = st.empty()
            agent_placeholder = st.empty()
            status_placeholder = st.empty()

            # 에이전트 진행 상황 (실제 파이프라인 단계 반영)
            for i, agent in enumerate(agents_status):
                agent["status"] = "실행 중"
                with agent_placeholder.container():
                    render_agent_progress(agents_status)

                progress = int((i + 1) / len(agents_status) * 80)
                with progress_placeholder.container():
                    render_progress_bar(progress, agent["doing"])

                time.sleep(0.5)
                agent["status"] = "완료"

            # API 호출
            with status_placeholder.container():
                st.info("API 서버로 분석 요청을 전송 중입니다...")

            result = api_call("POST", "/analyze_case", case)

            if result:
                st.session_state.analysis_result = result

                with agent_placeholder.container():
                    for a in agents_status:
                        a["status"] = "완료"
                    render_agent_progress(agents_status)

                with progress_placeholder.container():
                    render_progress_bar(100, "분석이 완료되었습니다!")

                status_placeholder.empty()
                st.rerun()
            else:
                # API 서버 없이도 동작하도록 직접 분석 실행
                with status_placeholder.container():
                    st.warning("API 서버에 연결할 수 없어 직접 분석을 실행합니다...")

                import asyncio
                from agents.orchestrator import AgentOrchestrator
                from models.schemas import CaseInput, EvidenceDocument

                evidence_docs = []
                for doc_data in case.get("evidence_docs", []):
                    evidence_docs.append(EvidenceDocument(
                        title=doc_data.get("title", ""),
                        content=doc_data.get("content", ""),
                        doc_type=doc_data.get("doc_type", "일반"),
                    ))

                case_input = CaseInput(
                    tenant_id=case.get("tenant_id", st.session_state.tenant_id),
                    case_title=case.get("case_title", ""),
                    facts=case.get("facts", ""),
                    plaintiff_claims=case.get("plaintiff_claims", ""),
                    defendant_claims=case.get("defendant_claims", ""),
                    evidence_docs=evidence_docs,
                    additional_context=case.get("additional_context", ""),
                )

                orchestrator = AgentOrchestrator()
                analysis_result = asyncio.run(orchestrator.analyze_case(case_input))
                st.session_state.analysis_result = analysis_result.model_dump()

                with agent_placeholder.container():
                    for a in agents_status:
                        a["status"] = "완료"
                    render_agent_progress(agents_status)

                with progress_placeholder.container():
                    render_progress_bar(100, "분석이 완료되었습니다!")

                status_placeholder.empty()
                st.rerun()

        # ─── 결과 표시 ───
        if st.session_state.analysis_result:
            result = st.session_state.analysis_result
            user_role = st.session_state.get("user_role", "")

            # 분석 ID + 의뢰인 입장
            st.markdown(
                f"<div style='font-size:12px; color:#9CA3AF; margin-bottom:8px;'>"
                f"분석 ID: {result.get('analysis_id', 'N/A')} | 의뢰인 입장: {user_role}</div>",
                unsafe_allow_html=True,
            )

            # ═══ 사건 요약 + 핵심 쟁점 (상단) ═══
            st.markdown('<div class="pwc-section-title">사건 요약 및 핵심 쟁점</div>', unsafe_allow_html=True)

            st.markdown(f"""
            <div class="pwc-result-section">
                <div>{result.get('사건요약', '결과 없음')}</div>
            </div>
            """, unsafe_allow_html=True)

            issues = result.get("핵심쟁점", [])
            if issues:
                st.markdown("")
                for i, issue in enumerate(issues, 1):
                    st.markdown(f"""
                    <div class="pwc-agent-item">
                        <span style="color:#D04A02;font-weight:700;margin-right:10px;">{i}</span>
                        <span>{issue}</span>
                    </div>
                    """, unsafe_allow_html=True)

            # ═══ 3개 관점 분석 (핵심 섹션) ═══
            st.markdown("")
            st.markdown('<div class="pwc-section-title">입장별 법률 분석</div>', unsafe_allow_html=True)

            tab_judge, tab_plaintiff, tab_defendant = st.tabs([
                "⚖️ 판사의 입장 (중립 분석)", "📋 원고의 입장", "🛡️ 피고의 입장",
            ])

            with tab_judge:
                st.markdown(f"""
                <div class="pwc-result-section" style="border-left-color: #2D2D2D;">
                    <div class="pwc-result-label" style="color: #2D2D2D;">판사의 중립 분석</div>
                    <div style="white-space:pre-wrap;">{result.get('판사중립정리', '결과 없음')}</div>
                </div>
                """, unsafe_allow_html=True)

            with tab_plaintiff:
                st.markdown(f"""
                <div class="pwc-result-section" style="border-left-color: #D04A02;">
                    <div class="pwc-result-label">원고 논리 구조</div>
                    <div style="white-space:pre-wrap;">{result.get('원고논리', '결과 없음')}</div>
                </div>
                """, unsafe_allow_html=True)

            with tab_defendant:
                st.markdown(f"""
                <div class="pwc-result-section" style="border-left-color: #1B5E20;">
                    <div class="pwc-result-label" style="color: #1B5E20;">피고 논리 구조</div>
                    <div style="white-space:pre-wrap;">{result.get('피고논리', '결과 없음')}</div>
                </div>
                """, unsafe_allow_html=True)

            # ═══ 상호 반박 구조 ═══
            with st.expander("주요 반박 구조 (원고 ↔ 피고)", expanded=False):
                st.markdown(f"""
                <div class="pwc-result-section">
                    <div style="white-space:pre-wrap;">{result.get('주요반박구조', '결과 없음')}</div>
                </div>
                """, unsafe_allow_html=True)

            # ═══ 리스크 평가 (상세) ═══
            st.markdown("")
            st.markdown('<div class="pwc-section-title">리스크 평가</div>', unsafe_allow_html=True)

            col_risk, col_win = st.columns(2)

            with col_risk:
                render_risk_score(result.get("리스크점수", 50))

            with col_win:
                win_prob = result.get("승소가능성평가", {})
                st.markdown("""
                <div class="pwc-card" style="text-align: center; padding-bottom: 12px;">
                    <div class="pwc-result-label">승소 가능성 평가</div>
                </div>
                """, unsafe_allow_html=True)
                col_p, col_d = st.columns(2)
                with col_p:
                    prob_p = win_prob.get("원고", "Medium")
                    color_p = "#28A745" if prob_p == "High" else "#EB8C00" if prob_p == "Medium" else "#E0301E"
                    st.markdown(
                        f"<div style='text-align:center;'>"
                        f"<div style='font-size:12px;color:#6B7280;'>원고</div>"
                        f"<div style='font-size:28px;font-weight:700;color:{color_p};'>{prob_p}</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                with col_d:
                    prob_d = win_prob.get("피고", "Medium")
                    color_d = "#28A745" if prob_d == "High" else "#EB8C00" if prob_d == "Medium" else "#E0301E"
                    st.markdown(
                        f"<div style='text-align:center;'>"
                        f"<div style='font-size:12px;color:#6B7280;'>피고</div>"
                        f"<div style='font-size:28px;font-weight:700;color:{color_d};'>{prob_d}</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            # 리스크 평가 상세 설명
            if win_prob.get("이유"):
                st.markdown(f"""
                <div class="pwc-result-section">
                    <div class="pwc-result-label">평가 근거</div>
                    <div style="white-space:pre-wrap;">{win_prob['이유']}</div>
                </div>
                """, unsafe_allow_html=True)

            # ═══ 추가 증거 + 근거 출처 + 감사 로그 ═══
            st.markdown("")
            tab_ev, tab_src, tab_audit = st.tabs(["추가 필요 증거", "근거 출처", "감사 로그"])

            with tab_ev:
                for evidence in result.get("추가필요증거", []):
                    st.markdown(f"- {evidence}")
                if not result.get("추가필요증거"):
                    st.markdown("_추가 필요 증거 없음_")

            with tab_src:
                for source in result.get("근거출처", []):
                    st.markdown(f"- {source}")
                if not result.get("근거출처"):
                    st.markdown("_근거 출처 없음_")

            with tab_audit:
                st.markdown(f"""
                <div style="white-space:pre-wrap; font-size:12px; color:#6B7280;">
                {result.get('감사로그요약', '로그 없음')}</div>
                """, unsafe_allow_html=True)

            # JSON 다운로드
            st.markdown("")
            result_json = json.dumps(result, ensure_ascii=False, indent=2)
            st.download_button(
                label="분석 결과 JSON 다운로드",
                data=result_json,
                file_name=f"analysis_{result.get('analysis_id', 'result')}.json",
                mime="application/json",
            )

            render_disclaimer()

        # 네비게이션
        st.markdown("")
        col_prev, col_spacer, col_next = st.columns([1, 4, 1])
        with col_prev:
            if st.button("← 이전", use_container_width=True):
                st.session_state.current_step = 3
                st.session_state.analysis_result = None
                st.rerun()
        with col_next:
            if st.button("새 분석 시작", use_container_width=True, type="primary"):
                st.session_state.current_step = 1
                st.session_state.analysis_result = None
                st.session_state.case_data = None
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
