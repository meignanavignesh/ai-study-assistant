from pydantic import BaseModel, Field


class Flashcard(BaseModel):
    front: str
    back: str


class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    answer: str
    explanation: str


class StudyPlanItem(BaseModel):
    day: str
    focus: str
    tasks: list[str]


class StudyAnalysis(BaseModel):
    title: str
    difficulty: str
    source_text: str
    summary: str
    key_points: list[str]
    key_concepts: list[str]
    flashcards: list[Flashcard]
    quiz: list[QuizQuestion]
    study_plan: list[StudyPlanItem]


class ChatRequest(BaseModel):
    notes: str = Field(min_length=20)
    question: str = Field(min_length=3)


class ChatResponse(BaseModel):
    answer: str
    supporting_points: list[str]
