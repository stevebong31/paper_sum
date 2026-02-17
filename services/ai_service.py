import time
import re
from google import genai
from google.genai import types
from typing import List, Dict

BATCH_SIZE = 8
MAX_RETRIES = 5


def get_client(api_key: str):
    """Gemini 클라이언트를 생성합니다."""
    return genai.Client(api_key=api_key)


def _call_with_retry(client, model_name: str, prompt: str, temperature: float = 0.3, max_tokens: int = 2000) -> str:
    """Rate limit 발생 시 자동 대기 후 재시도합니다."""
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                )
            )
            return response.text
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                wait_match = re.search(r'retry in ([\d.]+)s', error_str, re.IGNORECASE)
                if wait_match:
                    wait_time = float(wait_match.group(1)) + 2
                else:
                    wait_time = 15 * (attempt + 1)
                print(f"[Rate Limit] {wait_time:.0f}초 대기 후 재시도... ({attempt+1}/{MAX_RETRIES})")
                time.sleep(wait_time)
            else:
                raise
    raise Exception("Rate limit 재시도 횟수를 초과했습니다. 잠시 후 다시 시도해주세요.")


def summarize_paper(client, full_text: str, model_name: str) -> str:
    """논문의 핵심 내용을 요약합니다."""
    text_truncated = full_text[:15000]

    prompt = (
        "당신은 학술 논문 전문 요약가입니다. "
        "논문의 핵심 내용을 한국어로 명확하고 구조적으로 요약해주세요. "
        "다음 항목을 포함하세요:\n"
        "1. 연구 목적 및 동기\n"
        "2. 핵심 방법론\n"
        "3. 주요 결과 및 발견\n"
        "4. 의의 및 한계점\n\n"
        "마크다운 형식으로 깔끔하게 작성하세요.\n\n"
        f"---\n\n다음 논문을 요약해주세요:\n\n{text_truncated}"
    )

    return _call_with_retry(client, model_name, prompt, temperature=0.3, max_tokens=2000)


def _translate_batch(client, paragraphs: List[str], model_name: str) -> List[str]:
    """여러 문단을 한 번의 API 호출로 일괄 번역합니다."""
    numbered = "\n\n".join(
        f"[PARA {i+1}]\n{p}" for i, p in enumerate(paragraphs)
    )

    prompt = (
        "당신은 학술 논문 전문 번역가입니다. "
        "아래의 영어 학술 논문 문단들을 자연스러운 한국어로 정확하게 번역하세요. "
        "전문 용어는 영어 원문을 괄호 안에 병기하세요.\n\n"
        "중요 규칙:\n"
        "- 각 문단의 번역은 반드시 [PARA 번호] 태그로 시작하세요.\n"
        "- 문단 번호 순서를 유지하세요.\n"
        "- 번역문만 출력하세요.\n\n"
        f"---\n\n{numbered}"
    )

    result = _call_with_retry(client, model_name, prompt, temperature=0.2, max_tokens=4000)

    translations = []
    parts = re.split(r'\[PARA \d+\]\s*', result)
    parts = [p.strip() for p in parts if p.strip()]

    for i in range(len(paragraphs)):
        if i < len(parts):
            translations.append(parts[i])
        else:
            translations.append(paragraphs[i])

    return translations


def translate_sections(client, sections: List[Dict], model_name: str) -> List[Dict]:
    """각 섹션의 문단들을 한국어로 번역합니다 (배치 처리)."""
    translated_sections = []

    all_titles = [s["title"] for s in sections if len(s["title"].strip()) >= 3]
    translated_titles = _translate_titles_batch(client, all_titles, model_name)
    title_map = dict(zip(all_titles, translated_titles))

    for section in sections:
        paragraphs = section.get("paragraphs", [])

        short_paras = {}
        long_paras_idx = []
        long_paras_text = []

        for i, p in enumerate(paragraphs):
            if len(p.strip()) < 30:
                short_paras[i] = p
            else:
                long_paras_idx.append(i)
                long_paras_text.append(p)

        all_translations = {}
        for k, v in short_paras.items():
            all_translations[k] = v

        for batch_start in range(0, len(long_paras_text), BATCH_SIZE):
            batch_texts = long_paras_text[batch_start:batch_start + BATCH_SIZE]
            batch_indices = long_paras_idx[batch_start:batch_start + BATCH_SIZE]

            translated = _translate_batch(client, batch_texts, model_name)

            for idx, trans in zip(batch_indices, translated):
                all_translations[idx] = trans

            if batch_start + BATCH_SIZE < len(long_paras_text):
                time.sleep(1)

        translated_paragraphs = []
        for i, p in enumerate(paragraphs):
            translated_paragraphs.append({
                "original": p,
                "translated": all_translations.get(i, p)
            })

        t_title = title_map.get(section["title"], section["title"])
        translated_sections.append({
            "title": section["title"],
            "translated_title": t_title,
            "paragraphs": translated_paragraphs
        })

    return translated_sections


def _translate_titles_batch(client, titles: List[str], model_name: str) -> List[str]:
    """모든 섹션 제목을 한 번에 번역합니다."""
    if not titles:
        return []

    numbered = "\n".join(f"{i+1}. {t}" for i, t in enumerate(titles))

    prompt = (
        "학술 논문의 섹션 제목들을 한국어로 간결하게 번역하세요.\n"
        "번호를 유지하고 번역문만 출력하세요.\n\n"
        f"{numbered}"
    )

    result = _call_with_retry(client, model_name, prompt, temperature=0.1, max_tokens=500)

    translated = []
    for line in result.strip().split('\n'):
        cleaned = re.sub(r'^\d+[\.\)]\s*', '', line.strip())
        if cleaned:
            translated.append(cleaned)

    while len(translated) < len(titles):
        translated.append(titles[len(translated)])

    return translated[:len(titles)]


def process_paper(api_key: str, sections: List[Dict], full_text: str, model_name: str = "gemini-2.0-flash") -> Dict:
    """논문 전체를 처리합니다 (요약 + 번역)."""
    client = get_client(api_key)

    summary = summarize_paper(client, full_text, model_name)
    time.sleep(1)
    translated_sections = translate_sections(client, sections, model_name)

    return {
        "summary": summary,
        "sections": translated_sections
    }
