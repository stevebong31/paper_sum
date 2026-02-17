import os
import uuid
import asyncio
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from services.pdf_parser import parse_pdf
from services.web_scraper import download_pdf_from_url, is_valid_url
from services.ai_service import process_paper

load_dotenv()

app = FastAPI(title="논문 요약 AI 서비스")

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/process")
async def process_endpoint(
    request: Request,
    file: UploadFile = File(None),
    url: str = Form(None),
    api_key: str = Form(None),
    model: str = Form("gemini-2.0-flash"),
):
    """논문을 처리합니다 (PDF 업로드 또는 URL)."""
    final_api_key = api_key or os.getenv("GEMINI_API_KEY", "")

    if not final_api_key:
        raise HTTPException(
            status_code=400,
            detail="Google Gemini API 키가 필요합니다. .env 파일에 설정하거나 직접 입력해주세요."
        )

    pdf_bytes = None

    if file and file.filename:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="PDF 파일만 지원합니다.")
        pdf_bytes = await file.read()
    elif url:
        if not is_valid_url(url):
            raise HTTPException(status_code=400, detail="유효하지 않은 URL입니다.")
        try:
            pdf_bytes = download_pdf_from_url(url)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF 다운로드 실패: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="PDF 파일 또는 URL을 제공해주세요.")

    try:
        parsed = parse_pdf(pdf_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF 파싱 실패: {str(e)}")

    try:
        result = await asyncio.to_thread(
            process_paper,
            final_api_key,
            parsed["sections"],
            parsed["full_text"],
            model
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 처리 실패: {str(e)}")

    return JSONResponse(content=result)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
