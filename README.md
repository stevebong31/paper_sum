# PaperSum

논문 PDF를 업로드하거나 URL을 입력하면, AI가 핵심 요약과 문단별 한국어 번역을 제공하는 웹 서비스입니다.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green)
![Gemini](https://img.shields.io/badge/Google%20Gemini-2.0%20Flash-orange)

## 주요 기능

- **논문 입력** — PDF 파일 업로드 또는 URL 입력 (arXiv 링크 자동 변환)
- **핵심 요약** — 연구 목적, 방법론, 주요 결과, 의의/한계점을 구조적으로 요약
- **전문 번역** — 초록부터 결론까지 섹션별 문단 단위 한국어 번역
- **원문 보기** — 각 문단마다 citation 버튼을 눌러 영어 원문 확인 가능

## 시작하기

### 1. 설치

```bash
git clone https://github.com/stevebong31/paper_sum.git
cd paper_sum
pip install -r requirements.txt
```

### 2. API 키 설정

[Google AI Studio](https://aistudio.google.com/apikey)에서 무료 API 키를 발급받으세요.

```bash
# .env 파일 생성
cp .env.example .env
```

`.env` 파일에 발급받은 키를 입력합니다:

```
GEMINI_API_KEY=AIza...
```

> API 키는 웹 UI에서 직접 입력할 수도 있습니다.

### 3. 실행

```bash
python -m uvicorn app:app --port 8000
```

브라우저에서 `http://localhost:8000` 접속 후 논문 분석을 시작하세요.

## 프로젝트 구조

```
paper_sum/
├── app.py                 # FastAPI 서버
├── services/
│   ├── ai_service.py      # Gemini API 요약/번역 (배치 처리 + 자동 재시도)
│   ├── pdf_parser.py      # PDF 텍스트 추출 및 섹션 분리
│   └── web_scraper.py     # URL → PDF 다운로드
├── templates/
│   └── index.html         # 메인 페이지
├── static/
│   ├── style.css
│   └── script.js
├── requirements.txt
└── .env.example
```

## 사용 모델

| 모델 | 특징 |
|------|------|
| Gemini 2.0 Flash (기본) | 빠르고 무료 |
| Gemini 2.0 Flash Lite | 초경량 |
| Gemini 1.5 Pro | 고품질 |

## License

MIT
