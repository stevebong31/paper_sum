import re
import requests
from typing import Optional


def resolve_paper_url(url: str) -> str:
    """논문 URL을 PDF 다운로드 URL로 변환합니다."""
    url = url.strip()

    # arXiv abstract -> PDF
    arxiv_abs = re.match(r'https?://arxiv\.org/abs/(\d+\.\d+)', url)
    if arxiv_abs:
        return f"https://arxiv.org/pdf/{arxiv_abs.group(1)}.pdf"

    # arXiv PDF (이미 PDF URL)
    if re.match(r'https?://arxiv\.org/pdf/', url):
        if not url.endswith('.pdf'):
            url += '.pdf'
        return url

    # 직접 PDF 링크
    if url.lower().endswith('.pdf'):
        return url

    return url


def download_pdf_from_url(url: str) -> bytes:
    """URL에서 PDF를 다운로드합니다."""
    resolved_url = resolve_paper_url(url)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    response = requests.get(resolved_url, headers=headers, timeout=30, allow_redirects=True)
    response.raise_for_status()

    content_type = response.headers.get('content-type', '').lower()
    if 'pdf' not in content_type and not response.content[:5] == b'%PDF-':
        raise ValueError(
            f"URL이 PDF 파일을 가리키지 않습니다. Content-Type: {content_type}\n"
            f"직접 PDF 링크를 입력하거나, PDF 파일을 업로드해주세요."
        )

    return response.content


def is_valid_url(url: str) -> bool:
    """유효한 URL인지 확인합니다."""
    pattern = re.compile(
        r'^https?://'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|'
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$', re.IGNORECASE
    )
    return bool(pattern.match(url))
