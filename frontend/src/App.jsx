import {
  BookOpen,
  Brain,
  CalendarDays,
  CheckCircle2,
  FileText,
  HelpCircle,
  Layers3,
  Loader2,
  MessageSquareText,
  Send,
  Sparkles,
  Upload,
} from "lucide-react";
import { useMemo, useState } from "react";
import { analyzeNotes, askQuestion } from "./api";

const sampleNotes = `Machine learning is a branch of artificial intelligence that allows computers to learn patterns from data instead of being explicitly programmed. Supervised learning uses labelled examples to train a model for prediction tasks such as classification and regression. Unsupervised learning finds hidden structures in unlabelled data, including clusters and associations. Model evaluation is important because a model can perform well on training data but poorly on new data. Overfitting happens when a model memorizes noise instead of learning general patterns. Cross validation, regularization, and testing on unseen data help improve reliability.`;

const tabs = [
  { id: "summary", label: "Summary", icon: FileText },
  { id: "flashcards", label: "Flashcards", icon: Layers3 },
  { id: "quiz", label: "Quiz", icon: HelpCircle },
  { id: "chat", label: "Chat", icon: MessageSquareText },
  { id: "plan", label: "Plan", icon: CalendarDays },
];

function EmptyState() {
  return (
    <section className="empty-state" aria-label="No study session yet">
      <div className="study-visual" aria-hidden="true">
        <div className="book-shape">
          <span />
          <span />
          <span />
        </div>
        <div className="orbit one" />
        <div className="orbit two" />
      </div>
      <h2>Turn raw notes into a study session</h2>
      <p>Paste notes or upload a PDF/text file, then generate summaries, quizzes, flashcards, and a revision plan.</p>
    </section>
  );
}

function SummaryView({ analysis }) {
  return (
    <div className="content-grid">
      <section className="panel wide">
        <div className="section-title">
          <FileText size={18} />
          <h2>Smart Summary</h2>
        </div>
        <p className="summary-text">{analysis.summary}</p>
      </section>

      <section className="panel">
        <div className="section-title">
          <Brain size={18} />
          <h2>Key Concepts</h2>
        </div>
        <div className="concept-list">
          {analysis.key_concepts.map((concept) => (
            <span key={concept}>{concept}</span>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="section-title">
          <CheckCircle2 size={18} />
          <h2>Important Points</h2>
        </div>
        <ul className="clean-list">
          {analysis.key_points.map((point) => (
            <li key={point}>{point}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function FlashcardsView({ cards }) {
  const [flipped, setFlipped] = useState({});

  return (
    <div className="cards-grid">
      {cards.map((card, index) => (
        <button
          className={`flashcard ${flipped[index] ? "is-flipped" : ""}`}
          key={card.front}
          onClick={() => setFlipped((current) => ({ ...current, [index]: !current[index] }))}
          type="button"
        >
          <span className="card-label">{flipped[index] ? "Answer" : "Question"}</span>
          <strong>{flipped[index] ? card.back : card.front}</strong>
        </button>
      ))}
    </div>
  );
}

function QuizView({ quiz }) {
  const [answers, setAnswers] = useState({});

  return (
    <div className="quiz-list">
      {quiz.map((item, index) => {
        const selected = answers[index];
        return (
          <section className="panel" key={item.question}>
            <div className="question-heading">
              <span>Q{index + 1}</span>
              <h2>{item.question}</h2>
            </div>
            <div className="option-grid">
              {item.options.map((option) => {
                const isCorrect = selected && option === item.answer;
                const isWrong = selected === option && option !== item.answer;
                return (
                  <button
                    className={`option ${isCorrect ? "correct" : ""} ${isWrong ? "wrong" : ""}`}
                    key={option}
                    onClick={() => setAnswers((current) => ({ ...current, [index]: option }))}
                    type="button"
                  >
                    {option}
                  </button>
                );
              })}
            </div>
            {selected ? <p className="explanation">{item.explanation}</p> : null}
          </section>
        );
      })}
    </div>
  );
}

function ChatView({ notes }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAsk(event) {
    event.preventDefault();
    if (!question.trim()) {
      return;
    }

    const userQuestion = question.trim();
    setQuestion("");
    setError("");
    setLoading(true);
    setMessages((current) => [...current, { role: "user", text: userQuestion }]);

    try {
      const response = await askQuestion({ notes, question: userQuestion });
      setMessages((current) => [
        ...current,
        { role: "assistant", text: response.answer, support: response.supporting_points },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel chat-panel">
      <div className="chat-log" aria-live="polite">
        {messages.length === 0 ? (
          <p className="muted">Ask anything from your notes, like “What is overfitting?”</p>
        ) : null}
        {messages.map((message, index) => (
          <div className={`message ${message.role}`} key={`${message.text}-${index}`}>
            <p>{message.text}</p>
            {message.support?.length ? (
              <ul>
                {message.support.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            ) : null}
          </div>
        ))}
      </div>
      {error ? <p className="error">{error}</p> : null}
      <form className="chat-form" onSubmit={handleAsk}>
        <input
          aria-label="Question"
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question from your notes"
          value={question}
        />
        <button className="icon-button primary" disabled={loading} title="Send question" type="submit">
          {loading ? <Loader2 className="spin" size={18} /> : <Send size={18} />}
        </button>
      </form>
    </section>
  );
}

function PlanView({ plan }) {
  return (
    <div className="plan-list">
      {plan.map((item) => (
        <section className="panel plan-item" key={item.day}>
          <span>{item.day}</span>
          <h2>{item.focus}</h2>
          <ul className="clean-list">
            {item.tasks.map((task) => (
              <li key={task}>{task}</li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

function App() {
  const [notes, setNotes] = useState("");
  const [file, setFile] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [activeTab, setActiveTab] = useState("summary");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const wordCount = useMemo(() => notes.trim().split(/\s+/).filter(Boolean).length, [notes]);

  async function handleAnalyze(event) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const result = await analyzeNotes({ notes, file });
      setAnalysis(result);
      setActiveTab("summary");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function renderActiveView() {
    if (!analysis) {
      return <EmptyState />;
    }

    if (activeTab === "summary") {
      return <SummaryView analysis={analysis} />;
    }
    if (activeTab === "flashcards") {
      return <FlashcardsView cards={analysis.flashcards} />;
    }
    if (activeTab === "quiz") {
      return <QuizView quiz={analysis.quiz} />;
    }
    if (activeTab === "chat") {
      return <ChatView notes={analysis.source_text || notes} />;
    }
    return <PlanView plan={analysis.study_plan} />;
  }

  return (
    <main className="app-shell">
      <aside className="workspace">
        <div className="brand-row">
          <div className="brand-mark">
            <Sparkles size={20} />
          </div>
          <div>
            <h1>AI Study Assistant</h1>
            <p>Notes to revision kit</p>
          </div>
        </div>

        <form className="input-panel" onSubmit={handleAnalyze}>
          <label htmlFor="notes">Study notes</label>
          <textarea
            id="notes"
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Paste your class notes, textbook content, or lecture transcript here."
            value={notes}
          />

          <div className="upload-row">
            <label className="file-picker" htmlFor="file-upload">
              <Upload size={18} />
              <span>{file ? file.name : "Upload PDF/TXT"}</span>
            </label>
            <input
              accept=".pdf,.txt"
              id="file-upload"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
              type="file"
            />
            <button className="ghost-button" onClick={() => setNotes(sampleNotes)} type="button">
              Use sample
            </button>
          </div>

          {error ? <p className="error">{error}</p> : null}

          <button className="generate-button" disabled={loading} type="submit">
            {loading ? <Loader2 className="spin" size={18} /> : <Sparkles size={18} />}
            Generate Study Kit
          </button>
        </form>

        <div className="stats-strip" aria-label="Session stats">
          <div>
            <span>{wordCount}</span>
            <p>Words</p>
          </div>
          <div>
            <span>{analysis?.difficulty || "Ready"}</span>
            <p>Level</p>
          </div>
        </div>
      </aside>

      <section className="results-area">
        <header className="results-header">
          <div>
            <p className="eyebrow">Study Workspace</p>
            <h2>{analysis?.title || "Build your first session"}</h2>
          </div>
          <div className="tab-bar" role="tablist" aria-label="Study views">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  aria-selected={activeTab === tab.id}
                  className={activeTab === tab.id ? "active" : ""}
                  disabled={!analysis}
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  role="tab"
                  title={tab.label}
                  type="button"
                >
                  <Icon size={17} />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>
        </header>

        {renderActiveView()}
      </section>
    </main>
  );
}

export default App;
