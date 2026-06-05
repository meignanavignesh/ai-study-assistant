import math
import re
from collections import Counter

from .schemas import Flashcard, QuizQuestion, StudyAnalysis, StudyPlanItem


STOPWORDS = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "also",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "between",
    "both",
    "but",
    "by",
    "can",
    "did",
    "do",
    "does",
    "doing",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "further",
    "had",
    "has",
    "have",
    "having",
    "he",
    "her",
    "here",
    "hers",
    "him",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "itself",
    "just",
    "me",
    "more",
    "most",
    "my",
    "no",
    "nor",
    "not",
    "of",
    "off",
    "on",
    "once",
    "only",
    "or",
    "other",
    "our",
    "out",
    "over",
    "own",
    "same",
    "she",
    "should",
    "so",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "to",
    "too",
    "under",
    "until",
    "up",
    "very",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "why",
    "with",
    "you",
    "your",
    "brindha",
    "dr",
    "module",
    "page",
    "slide",
    "winsem",
    "swe",
    "vl",
}


NOISE_LINE_PATTERNS = [
    r"^\d{1,2}/\d{1,2}/\d{4}$",
    r"^\d+$",
    r"^dr\.?\s*brindha\.?\s*k\.?$",
    r"^professor.*$",
    r"^score$",
    r"^.*winsem.*$",
    r"^.*swe\d+.*$",
    r"^.*module[-\s]*\d+.*$",
]


CONCEPT_HINTS = {
    "algorithm",
    "architecture",
    "atomicity",
    "commit",
    "concurrency",
    "consistency",
    "coordinator",
    "database",
    "deadlock",
    "distributed",
    "failure",
    "isolation",
    "locking",
    "protocol",
    "recovery",
    "replication",
    "serializability",
    "site",
    "timestamp",
    "transaction",
}


def normalize_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text


def clean_extracted_text(text: str) -> str:
    text = text or ""
    text = text.replace("\u0000", " ")
    text = re.sub(r"[\uf000-\uf8ff]", ". ", text)
    text = re.sub(r"[•▪▫◦●■□]", ". ", text)
    text = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b", " ", text)
    text = re.sub(r"\bDr\.?\s*Brindha\.?\s*K\.?\b", " ", text, flags=re.I)
    text = re.sub(r"\bWINSEM[\w-]*\b", " ", text, flags=re.I)
    text = re.sub(r"\bVL_?SWE\d+_?\d*_?TH\b", " ", text, flags=re.I)
    text = re.sub(r"\bSWE\d+\b", " ", text, flags=re.I)

    cleaned_lines = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip(" -:\t")
        if not line:
            continue
        lower = line.lower()
        if any(re.match(pattern, lower, flags=re.I) for pattern in NOISE_LINE_PATTERNS):
            continue
        if len(line) <= 3:
            continue
        digit_ratio = sum(char.isdigit() for char in line) / max(len(line), 1)
        if digit_ratio > 0.25:
            continue
        cleaned_lines.append(line)

    cleaned = "\n".join(cleaned_lines)
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\n{2,}", "\n", cleaned)
    return cleaned.strip()


def split_sentences(text: str) -> list[str]:
    cleaned = clean_extracted_text(text)
    normalized = re.sub(r"\n+", ". ", cleaned)
    chunks = re.split(r"(?<=[.!?])\s+", normalize_text(normalized))
    sentences = []

    for chunk in chunks:
        sentence = cleanup_sentence(chunk)
        if is_useful_sentence(sentence):
            sentences.append(sentence)

    return dedupe_keep_order(sentences)


def cleanup_sentence(sentence: str) -> str:
    sentence = re.sub(r"\s+", " ", sentence or "").strip(" .:-")
    sentence = re.sub(r"\b[1-9]\d{1,2}\s+(?=[A-Z][A-Za-z])", " ", sentence)
    sentence = re.sub(r"\b(.{10,70}?)\s+\1\b", r"\1", sentence, flags=re.I)
    sentence = re.sub(r"\s+", " ", sentence).strip(" .:-")
    sentence = re.sub(r"^(phase|step)\s*[-:]?\s*", r"\1 ", sentence, flags=re.I)
    if sentence and sentence[-1] not in ".!?":
        sentence += "."
    return sentence


def is_useful_sentence(sentence: str) -> bool:
    if len(sentence) < 35:
        return False
    lower = sentence.lower()
    if "dr." in lower or "brindha" in lower or "winsem" in lower:
        return False
    if re.search(r"\bmodule[-\s]*\d+\b", lower):
        return False
    words = tokenize(sentence)
    if len(words) < 5:
        return False
    has_explanatory_signal = re.search(
        r"\b(is|are|refers to|occurs when|happens when|means|uses|receives|commits|writes|sends|reads|modified|prevents|executes|starts|ends)\b",
        lower,
    )
    if len(words) <= 7 and not has_explanatory_signal:
        return False
    digit_ratio = sum(char.isdigit() for char in sentence) / max(len(sentence), 1)
    return digit_ratio <= 0.18


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen = set()
    unique = []
    for item in items:
        key = re.sub(r"[^a-z0-9]+", " ", item.lower()).strip()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z-]{2,}", text.lower())
    return [word for word in words if word not in STOPWORDS]


def top_terms(text: str, limit: int = 10) -> list[str]:
    counts = Counter(tokenize(clean_extracted_text(text)))
    for term in list(counts):
        if term in CONCEPT_HINTS:
            counts[term] += 2
    return [word for word, _ in counts.most_common(limit)]


def score_sentence(sentence: str, term_scores: Counter[str]) -> float:
    words = tokenize(sentence)
    if not words:
        return 0.0
    raw_score = sum(term_scores[word] for word in words)
    concept_bonus = sum(1 for word in words if word in CONCEPT_HINTS) * 1.8
    definition_bonus = 5 if re.search(r"\b(is|are|refers to|occurs when|happens when|means)\b", sentence, re.I) else 0
    length_penalty = 1 + abs(len(words) - 22) / 35
    return (raw_score + concept_bonus + definition_bonus) / length_penalty


def summarize(text: str, sentence_count: int = 4) -> tuple[str, list[str]]:
    sentences = split_sentences(text)
    if not sentences:
        return normalize_text(clean_extracted_text(text))[:600], []

    frequencies = Counter(tokenize(clean_extracted_text(text)))
    ranked = sorted(
        enumerate(sentences),
        key=lambda item: score_sentence(item[1], frequencies),
        reverse=True,
    )

    chosen_indexes = sorted(index for index, _ in ranked[:sentence_count])
    summary_sentences = [sentences[index] for index in chosen_indexes]

    point_indexes = sorted(index for index, _ in ranked[: min(6, len(ranked))])
    key_points = [sentences[index] for index in point_indexes]
    return " ".join(summary_sentences), key_points


def estimate_difficulty(text: str) -> str:
    words = tokenize(clean_extracted_text(text))
    if not words:
        return "Beginner"

    average_length = sum(len(word) for word in words) / len(words)
    unique_ratio = len(set(words)) / max(len(words), 1)
    sentence_lengths = [len(tokenize(sentence)) for sentence in split_sentences(text)]
    average_sentence = sum(sentence_lengths) / max(len(sentence_lengths), 1)
    score = average_length * 0.55 + unique_ratio * 3 + average_sentence * 0.08

    if score >= 8:
        return "Advanced"
    if score >= 6.2:
        return "Intermediate"
    return "Beginner"


def make_title(text: str, terms: list[str]) -> str:
    concept_terms = [term for term in terms if term in CONCEPT_HINTS]
    if concept_terms:
        return f"{concept_terms[0].title()} Study Session"
    if terms:
        return f"{terms[0].title()} Study Session"
    first_line = normalize_text(clean_extracted_text(text)).split(".")[0]
    return first_line[:60] or "Study Session"


def make_flashcards(text: str, terms: list[str]) -> list[Flashcard]:
    sentences = split_sentences(text)
    cards: list[Flashcard] = []

    for term in terms[:8]:
        matching = [
            sentence for sentence in sentences if re.search(rf"\b{re.escape(term)}\b", sentence, re.I)
        ]
        answer = matching[0] if matching else f"{term.title()} is one of the key ideas in these notes."
        cards.append(
            Flashcard(
                front=f"What should you remember about {term.title()}?",
                back=answer,
            )
        )

    return cards


def make_quiz(text: str, terms: list[str]) -> list[QuizQuestion]:
    sentences = split_sentences(text)
    quiz: list[QuizQuestion] = []
    distractor_pool = [term.title() for term in terms]

    for index, term in enumerate(terms[:5]):
        source = next(
            (sentence for sentence in sentences if re.search(rf"\b{re.escape(term)}\b", sentence, re.I)),
            "",
        )
        if not source:
            continue

        answer = term.title()
        options = [answer]
        for distractor in distractor_pool:
            if distractor != answer and distractor not in options:
                options.append(distractor)
            if len(options) == 4:
                break
        while len(options) < 4:
            options.append(f"Concept {len(options)}")

        rotation = index % len(options)
        options = options[rotation:] + options[:rotation]

        quiz.append(
            QuizQuestion(
                question="Which concept is most directly connected to this idea: "
                + source[:150].rstrip()
                + "?",
                options=options,
                answer=answer,
                explanation=source,
            )
        )

    return quiz


def make_study_plan(terms: list[str], difficulty: str) -> list[StudyPlanItem]:
    focus_terms = terms[:9] or ["core ideas", "examples", "practice"]
    chunk_size = max(1, math.ceil(len(focus_terms) / 3))
    days = []

    for index in range(3):
        chunk = focus_terms[index * chunk_size : (index + 1) * chunk_size]
        if not chunk:
            chunk = focus_terms[:2]
        label = ", ".join(term.title() for term in chunk)
        days.append(
            StudyPlanItem(
                day=f"Day {index + 1}",
                focus=label,
                tasks=[
                    "Review the summary and rewrite it in your own words.",
                    "Practice the flashcards until you can answer without looking.",
                    "Take the quiz and revise every wrong answer.",
                ],
            )
        )

    if difficulty == "Advanced":
        days.append(
            StudyPlanItem(
                day="Day 4",
                focus="Application practice",
                tasks=[
                    "Create two original examples from the topic.",
                    "Teach the hardest concept out loud in five minutes.",
                    "Write a short comparison between related concepts.",
                ],
            )
        )

    return days


def analyze_notes(text: str) -> StudyAnalysis:
    cleaned = clean_extracted_text(text)
    terms = top_terms(cleaned, 12)
    summary, key_points = summarize(cleaned)
    difficulty = estimate_difficulty(cleaned)

    return StudyAnalysis(
        title=make_title(cleaned, terms),
        difficulty=difficulty,
        source_text=cleaned,
        summary=summary,
        key_points=key_points,
        key_concepts=[term.title() for term in terms[:10]],
        flashcards=make_flashcards(cleaned, terms),
        quiz=make_quiz(cleaned, terms),
        study_plan=make_study_plan(terms, difficulty),
    )


def answer_question(notes: str, question: str) -> tuple[str, list[str]]:
    sentences = split_sentences(notes)
    question_terms = set(tokenize(question))

    if not question_terms:
        return "Ask a more specific question about your notes.", []

    ranked = sorted(
        sentences,
        key=lambda sentence: len(question_terms.intersection(tokenize(sentence))),
        reverse=True,
    )
    supporting = [
        sentence for sentence in ranked[:3] if question_terms.intersection(tokenize(sentence))
    ]

    if not supporting:
        concepts = ", ".join(top_terms(notes, 5)).title()
        return (
            f"I could not find a direct match in the notes. The closest topics are {concepts}.",
            [],
        )

    answer = " ".join(supporting)
    return answer, supporting
