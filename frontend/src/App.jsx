import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import "./App.css";

// ── Agent step labels ────────────────────────────────────────────────────────
const AGENT_STEPS = [
  { key: "schema",    icon: "🗂️",  label: "Schema Agent",     desc: "Identifying relevant tables..." },
  { key: "sql",       icon: "🔧",  label: "SQL Agent",         desc: "Generating SQL query..." },
  { key: "retriever", icon: "🔍",  label: "Retriever Agent",   desc: "Executing query..." },
  { key: "synth",     icon: "🧠",  label: "Synthesizer Agent", desc: "Writing answer..." },
];

// ── Sample queries ───────────────────────────────────────────────────────────
const SAMPLE_QUERIES = [
  "List all Electronics products with price above 10000",
  "List all employees in the Sales department with their salaries",
  "Which product has the highest total quantity sold?",
  "Count orders by status (completed, cancelled, pending)",
  "What are the average sales per month in 2023?",
  "Show all customers from Mumbai who placed orders",
  "Which employee handled the most orders?",
];

export default function App() {
  const [question, setQuestion]     = useState("");
  const [history, setHistory]       = useState([]);
  const [loading, setLoading]       = useState(false);
  const [activeStep, setActiveStep] = useState(-1);
  const [darkMode, setDarkMode]     = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history, loading]);

  const simulateSteps = async () => {
    for (let i = 0; i < AGENT_STEPS.length; i++) {
      setActiveStep(i);
      await new Promise((r) => setTimeout(r, 700));
    }
    setActiveStep(-1);
  };

  const handleAsk = async () => {
    const q = question.trim();
    if (!q || loading) return;
    setQuestion("");
    setLoading(true);

    const userEntry = { type: "user", text: q };
    setHistory((h) => [...h, userEntry]);

    simulateSteps();

    try {
      const res = await axios.post("/ask", { question: q });
      const data = res.data;
      setHistory((h) => [...h, { type: "bot", data }]);
    } catch (err) {
      const msg =
        err.response?.data?.detail || "Something went wrong. Is the backend running?";
      setHistory((h) => [...h, { type: "error", text: msg }]);
    } finally {
      setLoading(false);
      setActiveStep(-1);
    }
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleAsk();
    }
  };

  return (
    <div className={`app ${darkMode ? "dark" : ""}`}>
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <span className="logo">🤖</span>
          <h1>DB Assistant</h1>
        </div>

        <button className="dark-toggle" onClick={() => setDarkMode(!darkMode)}>
          {darkMode ? "☀️ Light Mode" : "🌙 Dark Mode"}
        </button>

        <div className="sample-queries">
          <p className="section-label">Try these:</p>
          {SAMPLE_QUERIES.map((q, i) => (
            <button
              key={i}
              className="sample-btn"
              onClick={() => setQuestion(q)}
            >
              {q}
            </button>
          ))}
        </div>

        <div className="agents-info">
          <p className="section-label">Active Agents</p>
          {AGENT_STEPS.map((s, i) => (
            <div key={i} className={`agent-badge ${activeStep === i ? "active" : ""}`}>
              <span>{s.icon}</span>
              <span>{s.label}</span>
              {activeStep === i && <span className="spinner">●</span>}
            </div>
          ))}
        </div>
      </aside>

      {/* ── Main chat area ── */}
      <main className="chat-area">
        <header className="chat-header">
          <h2>Multi-Agent RAG System</h2>
          <p>Ask anything about Customers, Orders, Sales, Employees & Products</p>
        </header>

        <div className="messages">
          {history.length === 0 && (
            <div className="empty-state">
              <div className="empty-icon">💬</div>
              <p>Ask a question about your database in plain English!</p>
            </div>
          )}

          {history.map((entry, idx) => {
            if (entry.type === "user") {
              return (
                <div key={idx} className="msg user-msg">
                  <div className="bubble user-bubble">{entry.text}</div>
                </div>
              );
            }
            if (entry.type === "error") {
              return (
                <div key={idx} className="msg bot-msg">
                  <div className="bubble error-bubble">⚠️ {entry.text}</div>
                </div>
              );
            }
            // Bot response
            const d = entry.data;
            return (
              <div key={idx} className="msg bot-msg">
                <BotMessage data={d} />
              </div>
            );
          })}

          {loading && (
            <div className="msg bot-msg">
              <div className="loading-card">
                {AGENT_STEPS.map((s, i) => (
                  <div key={i} className={`loading-step ${activeStep >= i ? "done" : ""} ${activeStep === i ? "running" : ""}`}>
                    <span className="step-icon">{s.icon}</span>
                    <span className="step-label">{s.label}</span>
                    <span className="step-desc">
                      {activeStep === i ? s.desc : activeStep > i ? "✅ Done" : "⏳ Waiting"}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* ── Input area ── */}
        <div className="input-area">
          <textarea
            className="question-input"
            placeholder="Ask about your data... (e.g. 'Show top 5 customers by revenue in 2024')"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKey}
            rows={2}
            disabled={loading}
          />
          <button
            className={`ask-btn ${loading ? "disabled" : ""}`}
            onClick={handleAsk}
            disabled={loading}
          >
            {loading ? "⏳" : "Ask →"}
          </button>
        </div>
      </main>
    </div>
  );
}

// ── Bot message component ─────────────────────────────────────────────────────
function BotMessage({ data }) {
  const [expanded, setExpanded] = useState(false);
  const rows = data.intermediate_steps?.retriever_agent?.rows || [];
  const sql  = data.intermediate_steps?.sql_agent?.sql || "";
  const cols = rows.length > 0 ? Object.keys(rows[0]) : [];

  return (
    <div className="bot-card">
      {data.used_fallback && (
        <div className="fallback-badge">📄 Answer from Document Knowledge Base</div>
      )}

      {/* Answer */}
      <div className="answer-section">
        <span className="answer-icon">🧠</span>
        <p className="answer-text">{data.answer}</p>
      </div>

      {data.summary && (
        <div className="summary-chip">{data.summary}</div>
      )}

      {/* Toggle intermediate steps */}
      <button className="steps-toggle" onClick={() => setExpanded(!expanded)}>
        {expanded ? "▲ Hide" : "▼ Show"} Intermediate Steps
      </button>

      {expanded && (
        <div className="steps-panel">
          {/* Schema Agent */}
          <StepCard
            icon="🗂️"
            title="Schema Agent"
            content={
              <div>
                <b>Tables used:</b>{" "}
                {data.intermediate_steps.schema_agent.relevant_tables?.join(", ")}
                <br />
                <b>Reasoning:</b> {data.intermediate_steps.schema_agent.reasoning}
              </div>
            }
          />

          {/* SQL Agent */}
          <StepCard
            icon="🔧"
            title="SQL Agent"
            content={
              <div>
                <b>Query type:</b> {data.intermediate_steps.sql_agent.query_type}
                <br />
                <b>Explanation:</b> {data.intermediate_steps.sql_agent.explanation}
                <SqlBlock sql={sql} />
              </div>
            }
          />

          {/* Retriever Agent */}
          <StepCard
            icon="🔍"
            title="Retriever Agent"
            content={
              <div>
                <b>Rows returned:</b> {data.intermediate_steps.retriever_agent.row_count}
                {data.intermediate_steps.retriever_agent.error && (
                  <p className="error-text">Error: {data.intermediate_steps.retriever_agent.error}</p>
                )}
                {rows.length > 0 && (
                  <div className="table-wrap">
                    <table className="result-table">
                      <thead>
                        <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
                      </thead>
                      <tbody>
                        {rows.slice(0, 10).map((row, i) => (
                          <tr key={i}>
                            {cols.map((c) => (
                              <td key={c}>{String(row[c] ?? "—")}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {rows.length > 10 && (
                      <p className="table-note">Showing 10 of {rows.length} rows</p>
                    )}
                  </div>
                )}
              </div>
            }
          />
        </div>
      )}
    </div>
  );
}

function formatSql(sql) {
  const keywords = /\b(SELECT|FROM|JOIN|LEFT JOIN|RIGHT JOIN|INNER JOIN|OUTER JOIN|WHERE|AND|OR|GROUP BY|ORDER BY|HAVING|LIMIT|ON|AS|UNION|WITH|INSERT|UPDATE|SET)\b/gi;
  return sql
    .replace(/\s+/g, " ")           // collapse all whitespace
    .trim()
    .replace(keywords, "\n$1")      // newline before each keyword
    .replace(/,\s*/g, ",\n       ") // comma-separated columns on new lines
    .trim();
}

function SqlBlock({ sql }) {
  const [copied, setCopied] = useState(false);
  const sqlWithSemicolon = sql.trimEnd().endsWith(";") ? sql : sql + ";";
  const formatted = formatSql(sqlWithSemicolon);

  const handleCopy = () => {
    navigator.clipboard.writeText(sqlWithSemicolon);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="sql-block-wrap">
      <pre className="sql-block">{formatted}</pre>
      <button className="copy-btn" onClick={handleCopy}>
        {copied ? "✅ Copied!" : "📋 Copy"}
      </button>
    </div>
  );
}

function StepCard({ icon, title, content }) {
  return (
    <div className="step-card">
      <div className="step-card-header">
        <span>{icon}</span>
        <strong>{title}</strong>
      </div>
      <div className="step-card-body">{content}</div>
    </div>
  );
}
