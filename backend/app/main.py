from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .schemas import ChatRequest, ChatResponse, StudyAnalysis
from .study_engine import analyze_notes, answer_question, normalize_text


app = FastAPI(title="AI Study Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def extract_pdf_text(content: bytes) -> str:
    try:
        from io import BytesIO

        from pypdf import PdfReader
    except ImportError as exc:
        raise HTTPException(
            status_code=500,
            detail="PDF support requires pypdf. Install backend requirements.",
        ) from exc

    reader = PdfReader(BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


async def read_upload(file: UploadFile) -> str:
    content = await file.read()
    filename = file.filename.lower()

    if filename.endswith(".pdf"):
        return extract_pdf_text(content)

    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file encoding. Upload a PDF or UTF-8 text file.",
        ) from exc


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze", response_model=StudyAnalysis)
async def analyze(
    notes: Annotated[str, Form()] = "",
    file: UploadFile | None = File(default=None),
) -> StudyAnalysis:
    uploaded_text = await read_upload(file) if file else ""
    combined_raw = f"{notes}\n{uploaded_text}"
    combined = normalize_text(combined_raw)

    if len(combined) < 80:
        raise HTTPException(
            status_code=400,
            detail="Add at least a short paragraph of notes before generating study material.",
        )

    return analyze_notes(combined_raw)


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    answer, supporting_points = answer_question(request.notes, request.question)
    return ChatResponse(answer=answer, supporting_points=supporting_points)
