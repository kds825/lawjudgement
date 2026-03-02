"""
파일 처리 서비스
- 다양한 파일 형식 텍스트 추출
- PDF: 텍스트 추출 → 스캔본이면 Vision API
- 이미지: Vision API
- DOCX, XLSX, TXT 등 지원
"""
from __future__ import annotations

import base64
import io
import logging
from pathlib import Path
from typing import Any

from config import settings

logger = logging.getLogger(__name__)


class FileService:
    """파일 처리 및 텍스트 추출 서비스"""

    # 텍스트 기반 파일 확장자
    TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".xml", ".html", ".htm", ".log", ".rtf"}
    # 이미지 확장자 (Vision API 대상)
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".tif", ".webp"}
    # 지원 확장자 전체
    SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | IMAGE_EXTENSIONS | {".pdf", ".docx", ".xlsx", ".xls", ".pptx"}

    async def extract_text(self, file_bytes: bytes, filename: str) -> dict[str, Any]:
        """
        파일에서 텍스트를 추출합니다.

        Returns:
            {
                "text": str,           # 추출된 텍스트
                "method": str,         # 추출 방법 (text/vision/hybrid)
                "filename": str,
                "file_type": str,
                "page_count": int,     # PDF인 경우
                "is_scanned": bool,    # 스캔본 여부
            }
        """
        ext = Path(filename).suffix.lower()

        if ext == ".pdf":
            return await self._process_pdf(file_bytes, filename)
        elif ext == ".docx":
            return self._process_docx(file_bytes, filename)
        elif ext in (".xlsx", ".xls"):
            return self._process_excel(file_bytes, filename)
        elif ext == ".pptx":
            return self._process_pptx(file_bytes, filename)
        elif ext in self.IMAGE_EXTENSIONS:
            return await self._process_image(file_bytes, filename)
        elif ext in self.TEXT_EXTENSIONS:
            return self._process_text(file_bytes, filename)
        else:
            # 알 수 없는 형식: 텍스트로 시도
            return self._process_text(file_bytes, filename)

    # ─── PDF 처리 ─────────────────────────────
    async def _process_pdf(self, file_bytes: bytes, filename: str) -> dict[str, Any]:
        """PDF 처리: 텍스트 추출 → 스캔본이면 Vision API"""
        text = ""
        page_count = 0
        is_scanned = False

        # 1단계: pypdf로 텍스트 추출 시도
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(file_bytes))
            page_count = len(reader.pages)
            pages_text = []
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                pages_text.append(page_text)
            text = "\n\n".join(pages_text)
        except Exception as e:
            logger.warning(f"PDF 텍스트 추출 실패: {e}")

        # 2단계: 텍스트가 너무 적으면 스캔본으로 판단 → Vision API
        text_density = len(text.strip()) / max(page_count, 1)
        if text_density < 50:  # 페이지당 평균 50자 미만이면 스캔본으로 판단
            is_scanned = True
            logger.info(f"스캔본 PDF 감지: {filename} (페이지당 {text_density:.0f}자)")

            vision_text = await self._vision_extract_pdf(file_bytes, page_count)
            if vision_text:
                text = vision_text
                method = "vision"
            else:
                method = "text"
                if not text.strip():
                    text = f"[PDF 텍스트 추출 실패: {filename}. 스캔본으로 보이나 Vision API에 연결할 수 없습니다. API 키를 설정해주세요.]"
        else:
            method = "text"

        return {
            "text": text.strip(),
            "method": method,
            "filename": filename,
            "file_type": "PDF",
            "page_count": page_count,
            "is_scanned": is_scanned,
        }

    async def _vision_extract_pdf(self, file_bytes: bytes, page_count: int) -> str:
        """Vision API로 PDF 페이지 이미지에서 텍스트 추출"""
        try:
            # PDF 페이지를 이미지로 변환
            images = self._pdf_to_images(file_bytes, max_pages=min(page_count, 20))
            if not images:
                return ""

            all_text = []
            for i, img_bytes in enumerate(images):
                page_text = await self._call_vision_api(
                    img_bytes,
                    f"이 문서 이미지의 모든 텍스트를 정확하게 추출해주세요. "
                    f"표, 목록, 제목 등의 구조를 유지해주세요. "
                    f"(페이지 {i + 1}/{len(images)})"
                )
                if page_text:
                    all_text.append(f"--- 페이지 {i + 1} ---\n{page_text}")

            return "\n\n".join(all_text)
        except Exception as e:
            logger.warning(f"Vision PDF 추출 실패: {e}")
            return ""

    @staticmethod
    def _pdf_to_images(file_bytes: bytes, max_pages: int = 20) -> list[bytes]:
        """PDF를 페이지별 이미지(PNG)로 변환"""
        images = []
        try:
            from pypdf import PdfReader
            from PIL import Image

            reader = PdfReader(io.BytesIO(file_bytes))
            for i, page in enumerate(reader.pages[:max_pages]):
                # pypdf에서 이미지 추출 시도
                if page.images:
                    for img in page.images:
                        try:
                            pil_img = Image.open(io.BytesIO(img.data))
                            buf = io.BytesIO()
                            pil_img.save(buf, format="PNG")
                            images.append(buf.getvalue())
                            break  # 페이지당 하나만
                        except Exception:
                            continue

            # 이미지를 추출하지 못한 경우, 전체 PDF를 base64로 전달
            if not images:
                images.append(file_bytes)
        except Exception as e:
            logger.warning(f"PDF 이미지 변환 실패: {e}")
            # 폴백: PDF 바이너리 자체를 전달
            images.append(file_bytes)

        return images

    # ─── 이미지 처리 ──────────────────────────
    async def _process_image(self, file_bytes: bytes, filename: str) -> dict[str, Any]:
        """이미지 파일: Vision API로 텍스트 추출"""
        text = await self._call_vision_api(
            file_bytes,
            "이 이미지의 모든 텍스트를 정확하게 추출해주세요. "
            "표, 목록, 제목 등의 구조를 유지해주세요. "
            "텍스트가 없으면 이미지 내용을 상세히 설명해주세요."
        )

        if not text:
            text = f"[이미지 텍스트 추출 실패: {filename}. Vision API에 연결할 수 없습니다. API 키를 설정해주세요.]"

        return {
            "text": text,
            "method": "vision",
            "filename": filename,
            "file_type": "이미지",
            "page_count": 1,
            "is_scanned": True,
        }

    # ─── Vision API 호출 ─────────────────────
    async def _call_vision_api(self, image_bytes: bytes, prompt: str) -> str:
        """Vision API 호출 (OpenAI 호환 API 사용)"""
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
            )
            b64 = base64.b64encode(image_bytes).decode("utf-8")

            # 파일 형식 감지
            content_type = "image/png"
            if image_bytes[:4] == b"%PDF":
                content_type = "application/pdf"
            elif image_bytes[:2] == b"\xff\xd8":
                content_type = "image/jpeg"

            response = await client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{content_type};base64,{b64}",
                                    "detail": "high",
                                },
                            },
                        ],
                    }
                ],
                max_tokens=4096,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"Vision API 호출 실패: {e}")
            return ""

    # ─── DOCX 처리 ────────────────────────────
    @staticmethod
    def _process_docx(file_bytes: bytes, filename: str) -> dict[str, Any]:
        """DOCX 파일 텍스트 추출"""
        try:
            from docx import Document

            doc = Document(io.BytesIO(file_bytes))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

            # 테이블 내용도 추출
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)

            text = "\n".join(paragraphs)
        except Exception as e:
            text = f"[DOCX 파일 읽기 실패: {e}]"

        return {
            "text": text,
            "method": "text",
            "filename": filename,
            "file_type": "DOCX",
            "page_count": 0,
            "is_scanned": False,
        }

    # ─── Excel 처리 ───────────────────────────
    @staticmethod
    def _process_excel(file_bytes: bytes, filename: str) -> dict[str, Any]:
        """Excel 파일 텍스트 추출"""
        try:
            import pandas as pd

            xls = pd.ExcelFile(io.BytesIO(file_bytes))
            all_text = []
            for sheet_name in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet_name)
                all_text.append(f"[시트: {sheet_name}]")
                all_text.append(df.to_string(index=False))

            text = "\n\n".join(all_text)
        except Exception as e:
            text = f"[Excel 파일 읽기 실패: {e}]"

        return {
            "text": text,
            "method": "text",
            "filename": filename,
            "file_type": "Excel",
            "page_count": 0,
            "is_scanned": False,
        }

    # ─── PPTX 처리 ────────────────────────────
    @staticmethod
    def _process_pptx(file_bytes: bytes, filename: str) -> dict[str, Any]:
        """PPTX 파일 텍스트 추출"""
        try:
            from pptx import Presentation

            prs = Presentation(io.BytesIO(file_bytes))
            slides_text = []
            for i, slide in enumerate(prs.slides, 1):
                texts = []
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            if para.text.strip():
                                texts.append(para.text.strip())
                if texts:
                    slides_text.append(f"[슬라이드 {i}]\n" + "\n".join(texts))

            text = "\n\n".join(slides_text)
        except ImportError:
            text = f"[PPTX 읽기 실패: python-pptx 패키지를 설치해주세요]"
        except Exception as e:
            text = f"[PPTX 파일 읽기 실패: {e}]"

        return {
            "text": text,
            "method": "text",
            "filename": filename,
            "file_type": "PPTX",
            "page_count": 0,
            "is_scanned": False,
        }

    # ─── 텍스트 파일 처리 ─────────────────────
    @staticmethod
    def _process_text(file_bytes: bytes, filename: str) -> dict[str, Any]:
        """텍스트 파일 읽기"""
        # 인코딩 자동 감지
        for encoding in ("utf-8", "cp949", "euc-kr", "latin-1"):
            try:
                text = file_bytes.decode(encoding)
                break
            except (UnicodeDecodeError, LookupError):
                continue
        else:
            text = file_bytes.decode("utf-8", errors="replace")

        return {
            "text": text,
            "method": "text",
            "filename": filename,
            "file_type": "텍스트",
            "page_count": 0,
            "is_scanned": False,
        }


# 싱글톤 인스턴스
file_service = FileService()
