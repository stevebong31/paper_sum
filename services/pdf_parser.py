import pdfplumber
import re
import io
from typing import List, Dict, Optional


SECTION_KEYWORDS = [
    "abstract", "introduction", "background", "related work",
    "method", "methodology", "approach", "proposed",
    "experiment", "result", "evaluation", "discussion",
    "conclusion", "future work", "reference", "acknowledgment",
    "appendix", "supplementary",
]


def extract_text_from_pdf(pdf_source) -> str:
    """PDF 파일에서 텍스트를 추출합니다."""
    if isinstance(pdf_source, bytes):
        pdf_source = io.BytesIO(pdf_source)

    full_text = ""
    with pdfplumber.open(pdf_source) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
    return full_text


def _is_section_header(line: str) -> bool:
    """섹션 헤더인지 판별합니다."""
    cleaned = line.strip().lower()
    cleaned_no_num = re.sub(r'^[\d\.\s]+', '', cleaned)

    for keyword in SECTION_KEYWORDS:
        if cleaned_no_num.startswith(keyword):
            if len(line.strip()) < 80:
                return True
    return False


def split_into_sections(text: str) -> List[Dict[str, str]]:
    """논문 텍스트를 섹션별로 분리합니다."""
    lines = text.split('\n')
    sections = []
    current_title = "Title / Header"
    current_content_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            current_content_lines.append("")
            continue

        if _is_section_header(stripped):
            content = '\n'.join(current_content_lines).strip()
            if content:
                sections.append({
                    "title": current_title,
                    "content": content
                })
            current_title = stripped
            current_content_lines = []
        else:
            current_content_lines.append(stripped)

    content = '\n'.join(current_content_lines).strip()
    if content:
        sections.append({
            "title": current_title,
            "content": content
        })

    return sections


def split_into_paragraphs(text: str) -> List[str]:
    """텍스트를 문단 단위로 분리합니다."""
    paragraphs = re.split(r'\n\s*\n', text)
    result = []
    for p in paragraphs:
        cleaned = p.strip()
        if cleaned and len(cleaned) > 20:
            cleaned = re.sub(r'\s+', ' ', cleaned)
            result.append(cleaned)
    return result


def parse_pdf(pdf_source) -> Dict:
    """PDF를 파싱하여 구조화된 데이터를 반환합니다."""
    full_text = extract_text_from_pdf(pdf_source)

    if not full_text.strip():
        raise ValueError("PDF에서 텍스트를 추출할 수 없습니다.")

    sections = split_into_sections(full_text)

    structured_sections = []
    for section in sections:
        paragraphs = split_into_paragraphs(section["content"])
        structured_sections.append({
            "title": section["title"],
            "content": section["content"],
            "paragraphs": paragraphs
        })

    return {
        "full_text": full_text,
        "sections": structured_sections
    }
