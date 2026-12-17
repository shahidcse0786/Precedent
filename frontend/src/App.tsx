
import { useEffect, useState, type FormEvent } from "react";
import "./App.css";
import {
  getIncidents,
  createIncident,
  getReviewHistory,
  type Incident,
  type ReviewHistory,
} from "./api";
import PRAuditor from "./tabs/PRAuditor";

type HealthStatus = {
  status: string;
  app: string;
  message: string;
};

type HistoryFix = ReviewHistory["fixes"][number] & {
  status?: string;
};

type HistoryReview = Omit<ReviewHistory, "fixes"> & {
  fixes: HistoryFix[];
};

type Tab = "overview" | "auditor" | "history";

const navigation: {
  id: Tab;
  icon: string;
  label: string;
}[] = [
  { id: "overview", icon: "⌂", label: "Overview" },
  { id: "auditor", icon: "⑂", label: "PR Auditor" },
  { id: "history", icon: "◷", label: "Review History" },
];

function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [reviews, setReviews] = useState<HistoryReview[]>([]);

  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState("");

  const [activeTab, setActiveTab] = useState<Tab>("overview");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [rootCause, setRootCause] = useState("");
  const [resolution, setResolution] = useState("");
  const [repository, setRepository] = useState("");

  async function loadIncidents() {
    try {
      const data = await getIncidents();
      setIncidents(data);
      setError("");
    } catch {
      setError("Could not load incidents.");
    } finally {
      setLoading(false);
    }
  }

  async function loadReviewHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const data = await getReviewHistory();
      setReviews(data as HistoryReview[]);
    } catch {
      setHistoryError("Could not load review history.");
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    fetch("http://127.0.0.1:8000/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend unavailable");
        }
        return response.json();
      })
      .then((data: HealthStatus) => setHealth(data))
      .catch(() => setHealth(null));

    void loadIncidents();
  }, []);

  useEffect(() => {
    if (activeTab === "history" || activeTab === "overview") {
      void loadReviewHistory();
    }
  }, [activeTab]);

  async function handleCreateIncident(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setSaving(true);
    setSuccess("");
    setError("");

    try {
      await createIncident({
        title,
        description,
        root_cause: rootCause || null,
        resolution: resolution || null,
        repository: repository || null,
      });

      setTitle("");
      setDescription("");
      setRootCause("");
      setResolution("");
      setRepository("");

      setSuccess("Incident recorded successfully.");
      await loadIncidents();
    } catch {
      setError("Could not save the incident. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  const blockedReviews = reviews.filter(
    (review) => review.verdict === "BLOCKED"
  ).length;

  const warningReviews = reviews.filter(
    (review) => review.verdict === "WARNING"
  ).length;

  const approvedReviews = reviews.filter(
    (review) => review.verdict === "APPROVED"
  ).length;

  const acceptedFixes = reviews.reduce(
    (total, review) =>
      total +
      review.fixes.filter((fix) => fix.status === "accepted").length,
    0
  );

  
  return (
    <main className="dashboard">
      {/* SIDEBAR */}

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">◈</div>
          <div>
            <h2>precedent<span>.</span></h2>
            <p>AI ARCHITECTURE GUARDIAN</p>
          </div>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          {navigation.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${
                activeTab === item.id ? "active" : ""
              }`}
              onClick={() => setActiveTab(item.id)}
              aria-current={activeTab === item.id ? "page" : undefined}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
              {activeTab === item.id && (
                <span className="nav-indicator" />
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-label secondary-label">
          SYSTEM
        </div>

        <div className="sidebar-system">
          <span className="system-icon">⌘</span>
          <div>
            <strong>Local environment</strong>
            <small>Development workspace</small>
          </div>
          <span
            className={`system-light ${
              health ? "online" : "offline"
            }`}
          />
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-bottom-mark">◈</div>
          <div>
            <strong>Remember every mistake.</strong>
            <small>Never repeat it.</small>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}

      <section className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>PRECEDENT</span>
            <span className="breadcrumb-separator">/</span>
            <strong>
              {activeTab === "overview"
                ? "Overview"
                : activeTab === "auditor"
                  ? "PR Auditor"
                  : "Review History"}
            </strong>
          </div>

          <div className="topbar-right">
            <div className="environment-pill">
              <span className="environment-dot" />
              LOCAL DEVELOPMENT
            </div>

            <div
              className={`status-pill ${
                health ? "status-online" : "status-offline"
              }`}
            >
              <span className="status-dot" />
              {health ? "System online" : "Backend offline"}
            </div>
          </div>
        </header>

        {/* OVERVIEW */}

        {activeTab === "overview" && (
          <>
            <section className="page-heading">
              <div>
                <p className="eyebrow">ENGINEERING INTELLIGENCE / 01</p>
                <h1>Architecture command centre</h1>
                <p className="page-description">
                  Your engineering memory. Your architecture guard.
                  Your next line of defence.
                </p>
              </div>

              <button
                className="refresh-button"
                type="button"
                onClick={() => {
                  void loadIncidents();
                  void loadReviewHistory();
                }}
              >
                ↻ <span>Refresh data</span>
              </button>
            </section>

            {/* HERO */}

            <section className="hero-panel">
              <div className="hero-content">
                <div className="hero-badge">
                  <span className="hero-badge-icon">✳</span>
                  INTELLIGENCE THAT REMEMBERS
                </div>

                <h2>
                  Don't just review code.
                  <br />
                  <span>Remember why it matters.</span>
                </h2>

                <p>
                  Precedent connects historical engineering incidents,
                  architecture standards and AI-powered code review
                  to stop recurring mistakes before they become problems.
                </p>

                <button
                  className="hero-button"
                  type="button"
                  onClick={() => setActiveTab("auditor")}
                >
                  <span>⑂</span>
                  Review a pull request
                  <span className="button-arrow">↗</span>
                </button>
              </div>

              <div className="hero-visual" aria-hidden="true">
                <div className="orbit orbit-one" />
                <div className="orbit orbit-two" />
                <div className="orbit orbit-three" />

                <div className="orbit-core">
                  <span>◈</span>
                </div>

                <div className="orbit-node node-top">✳</div>
                <div className="orbit-node node-right">⌘</div>
                <div className="orbit-node node-bottom">✓</div>
                <div className="orbit-node node-left">⑂</div>
              </div>

              <div className="hero-glow" />
            </section>

            {/* METRICS */}

            <section className="metrics-grid">
              <article className="metric-card purple-card">
                <div className="metric-top">
                  <span className="metric-icon">◈</span>
                  <span className="metric-label">ENGINEERING MEMORY</span>
                </div>
                <strong>{loading ? "—" : incidents.length}</strong>
                <div className="metric-bottom">
                  <span>Recorded incidents</span>
                  <span className="metric-symbol">↗</span>
                </div>
              </article>

              <article className="metric-card blue-card">
                <div className="metric-top">
                  <span className="metric-icon">⑂</span>
                  <span className="metric-label">CODE INTELLIGENCE</span>
                </div>
                <strong>
                  {historyLoading ? "—" : reviews.length}
                </strong>
                <div className="metric-bottom">
                  <span>PR reviews recorded</span>
                  <span className="metric-symbol">↗</span>
                </div>
              </article>

              <article className="metric-card red-card">
                <div className="metric-top">
                  <span className="metric-icon">⛨</span>
                  <span className="metric-label">RISK CONTROL</span>
                </div>
                <strong>{historyLoading ? "—" : blockedReviews}</strong>
                <div className="metric-bottom">
                  <span>Blocked reviews</span>
                  <span className="metric-symbol">↗</span>
                </div>
              </article>

              <article className="metric-card green-card">
                <div className="metric-top">
                  <span className="metric-icon">✓</span>
                  <span className="metric-label">FIX INTELLIGENCE</span>
                </div>
                <strong>{historyLoading ? "—" : acceptedFixes}</strong>
                <div className="metric-bottom">
                  <span>Accepted fixes</span>
                  <span className="metric-symbol">↗</span>
                </div>
              </article>
            </section>

            {/* PIPELINE */}

            <section className="section-block">
              <div className="section-title-row">
                <div>
                  <p className="eyebrow">THE PRECEDENT ENGINE</p>
                  <h2>How intelligence becomes protection</h2>
                </div>
                <span className="section-index">01 — 05</span>
              </div>

              <div className="pipeline">
                <div className="pipeline-step">
                  <div className="pipeline-icon pipeline-blue">⑂</div>
                  <span className="pipeline-number">01</span>
                  <strong>Code change</strong>
                  <small>PR submitted</small>
                </div>

                <div className="pipeline-connector">
                  <span>→</span>
                </div>

                <div className="pipeline-step">
                  <div className="pipeline-icon pipeline-purple">◈</div>
                  <span className="pipeline-number">02</span>
                  <strong>Memory recall</strong>
                  <small>Hindsight</small>
                </div>

                <div className="pipeline-connector">
                  <span>→</span>
                </div>

                <div className="pipeline-step">
                  <div className="pipeline-icon pipeline-blue">✳</div>
                  <span className="pipeline-number">03</span>
                  <strong>AI reasoning</strong>
                  <small>Groq</small>
                </div>

                <div className="pipeline-connector">
                  <span>→</span>
                </div>

                <div className="pipeline-step">
                  <div className="pipeline-icon pipeline-amber">⛨</div>
                  <span className="pipeline-number">04</span>
                  <strong>Verification</strong>
                  <small>Rules & evidence</small>
                </div>

                <div className="pipeline-connector">
                  <span>→</span>
                </div>

                <div className="pipeline-step">
                  <div className="pipeline-icon pipeline-green">✓</div>
                  <span className="pipeline-number">05</span>
                  <strong>Action</strong>
                  <small>Fix & feedback</small>
                </div>
              </div>
            </section>

            {/* INTELLIGENCE BREAKDOWN */}

            <section className="overview-grid">
              <article className="panel verdict-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">REVIEW DISTRIBUTION</p>
                    <h3>Decision intelligence</h3>
                  </div>
                  <span className="panel-icon">◉</span>
                </div>

                {reviews.length > 0 ? (
                  <>
                    <div className="verdict-bar">
                      <div
                        className="bar-approved"
                        style={{
                          width: `${(approvedReviews / reviews.length) * 100}%`,
                        }}
                      />
                      <div
                        className="bar-warning"
                        style={{
                          width: `${(warningReviews / reviews.length) * 100}%`,
                        }}
                      />
                      <div
                        className="bar-blocked"
                        style={{
                          width: `${(blockedReviews / reviews.length) * 100}%`,
                        }}
                      />
                    </div>

                    <div className="legend-list">
                      <div>
                        <span className="legend-dot approved-dot" />
                        <span>Approved</span>
                        <strong>{approvedReviews}</strong>
                      </div>
                      <div>
                        <span className="legend-dot warning-dot" />
                        <span>Warning</span>
                        <strong>{warningReviews}</strong>
                      </div>
                      <div>
                        <span className="legend-dot blocked-dot" />
                        <span>Blocked</span>
                        <strong>{blockedReviews}</strong>
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="empty-visual">
                    <span>◉</span>
                    <p>Review data will appear here.</p>
                  </div>
                )}

                <div className="panel-footnote">
                  Based on {reviews.length} loaded review records.
                </div>
              </article>

              <article className="panel memory-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">MEMORY NETWORK</p>
                    <h3>Engineering knowledge</h3>
                  </div>
                  <span className="panel-icon">◈</span>
                </div>

                <div className="memory-visual">
                  <div className="memory-line memory-line-one" />
                  <div className="memory-line memory-line-two" />
                  <div className="memory-line memory-line-three" />

                  <div className="memory-node memory-node-main">
                    ◈
                  </div>
                  <div className="memory-node memory-node-a">!</div>
                  <div className="memory-node memory-node-b">✓</div>
                  <div className="memory-node memory-node-c">⌘</div>
                  <div className="memory-node memory-node-d">⑂</div>
                </div>

                <div className="memory-labels">
                  <span>INCIDENTS</span>
                  <span>PRECEDENTS</span>
                  <span>FIXES</span>
                </div>
              </article>
            </section>

            {/* ACTIVITY */}

            <section className="section-block activity-section">
              <div className="section-title-row">
                <div>
                  <p className="eyebrow">ENGINEERING MEMORY</p>
                  <h2>Recent incidents</h2>
                </div>

                <button
                  className="text-button"
                  type="button"
                  onClick={() => {
                    document
                      .getElementById("incident-entry")
                      ?.scrollIntoView({ behavior: "smooth" });
                  }}
                >
                  + Record incident
                </button>
              </div>

              {loading && (
                <div className="empty-state">
                  <span className="loading-spinner" />
                  Loading engineering memory...
                </div>
              )}

              {error && (
                <div className="message-error">{error}</div>
              )}

              {!loading && !error && incidents.length === 0 && (
                <div className="empty-state">
                  <span className="empty-icon">◈</span>
                  <strong>Your memory network starts here.</strong>
                  <p>Record an incident to build reusable engineering knowledge.</p>
                </div>
              )}

              {!loading &&
                incidents.slice(0, 5).map((incident) => (
                  <article className="incident-row" key={incident.id}>
                    <div className="incident-symbol">!</div>

                    <div className="incident-main">
                      <strong>{incident.title}</strong>
                      <p>{incident.description}</p>
                      <div className="incident-meta">
                        <span>#{incident.id}</span>
                        <span>{incident.repository || "Unknown repository"}</span>
                      </div>
                    </div>

                    <span
                      className={`incident-status ${
                        incident.resolved ? "resolved" : "unresolved"
                      }`}
                    >
                      {incident.resolved ? "RESOLVED" : "OPEN"}
                    </span>
                  </article>
                ))}

              {incidents.length > 5 && (
                <p className="list-footnote">
                  Showing 5 of {incidents.length} recorded incidents.
                </p>
              )}
            </section>

            {/* INCIDENT ENTRY */}

            <section
              className="panel incident-entry"
              id="incident-entry"
            >
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">CONTRIBUTE TO MEMORY</p>
                  <h3>Capture an engineering incident</h3>
                </div>
                <span className="panel-icon">＋</span>
              </div>

              <form
                className="incident-form"
                onSubmit={handleCreateIncident}
              >
                <div className="form-grid">
                  <label>
                    Incident title *
                    <input
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                      placeholder="e.g. Blocking HTTP call in async route"
                      required
                    />
                  </label>

                  <label>
                    Repository
                    <input
                      value={repository}
                      onChange={(event) => setRepository(event.target.value)}
                      placeholder="e.g. my-project"
                    />
                  </label>

                  <label className="full-field">
                    What happened? *
                    <textarea
                      value={description}
                      onChange={(event) => setDescription(event.target.value)}
                      placeholder="Describe the engineering problem..."
                      rows={3}
                      required
                    />
                  </label>

                  <label>
                    Root cause
                    <textarea
                      value={rootCause}
                      onChange={(event) => setRootCause(event.target.value)}
                      placeholder="What caused it?"
                      rows={2}
                    />
                  </label>

                  <label>
                    Resolution
                    <textarea
                      value={resolution}
                      onChange={(event) => setResolution(event.target.value)}
                      placeholder="How was it fixed?"
                      rows={2}
                    />
                  </label>
                </div>

                <div className="form-footer">
                  <span>◈ Knowledge becomes stronger with every incident.</span>
                  <button type="submit" disabled={saving}>
                    {saving ? "Saving..." : "Save to memory ↗"}
                  </button>
                </div>

                {success && (
                  <div className="message-success">{success}</div>
                )}

                {error && (
                  <div className="message-error">{error}</div>
                )}
              </form>
            </section>

            {/* SYSTEM FOOTER */}

            <footer className="app-footer">
              <span>◈ PRECEDENT</span>
              <span>AI ARCHITECTURE GUARDIAN</span>
              <span>VERSION 0.1.0</span>
            </footer>
          </>
        )}

        {/* PR AUDITOR */}

        {activeTab === "auditor" && (
          <>
            <section className="page-heading">
              <div>
                <p className="eyebrow">CODE INTELLIGENCE / 02</p>
                <h1>PR Auditor</h1>
                <p className="page-description">
                  Review code against engineering memory and architecture standards.
                </p>
              </div>
            </section>

            <div className="auditor-context">
              <div>
                <span className="context-icon">◈</span>
                <strong>Memory-aware review</strong>
                <small>Historical precedent retrieval</small>
              </div>
              <div>
                <span className="context-icon">✳</span>
                <strong>AI reasoning</strong>
                <small>Structured review verdict</small>
              </div>
              <div>
                <span className="context-icon">⛨</span>
                <strong>Fix verification</strong>
                <small>Evidence-based checks</small>
              </div>
            </div>

            <PRAuditor />
          </>
        )}

        {/* REVIEW HISTORY */}

        {activeTab === "history" && (
          <>
            <section className="page-heading">
              <div>
                <p className="eyebrow">ENGINEERING MEMORY / 03</p>
                <h1>Review history</h1>
                <p className="page-description">
                  Every decision leaves evidence. Every accepted fix becomes knowledge.
                </p>
              </div>

              <button
                className="refresh-button"
                type="button"
                disabled={historyLoading}
                onClick={() => void loadReviewHistory()}
              >
                ↻ <span>{historyLoading ? "Loading..." : "Refresh"}</span>
              </button>
            </section>

            <section className="metrics-grid history-metrics">
              <article className="metric-card blue-card">
                <div className="metric-top">
                  <span className="metric-icon">⑂</span>
                  <span className="metric-label">TOTAL REVIEWS</span>
                </div>
                <strong>{reviews.length}</strong>
                <div className="metric-bottom">
                  <span>Saved decisions</span>
                </div>
              </article>

              <article className="metric-card red-card">
                <div className="metric-top">
                  <span className="metric-icon">⛨</span>
                  <span className="metric-label">BLOCKED</span>
                </div>
                <strong>{blockedReviews}</strong>
                <div className="metric-bottom">
                  <span>Blocked review records</span>
                </div>
              </article>

              <article className="metric-card green-card">
                <div className="metric-top">
                  <span className="metric-icon">✓</span>
                  <span className="metric-label">ACCEPTED FIXES</span>
                </div>
                <strong>{acceptedFixes}</strong>
                <div className="metric-bottom">
                  <span>Recorded acceptances</span>
                </div>
              </article>
            </section>

            {historyError && (
              <div className="message-error">{historyError}</div>
            )}

            {historyLoading && (
              <div className="empty-state">
                <span className="loading-spinner" />
                Loading review records...
              </div>
            )}

            {!historyLoading &&
              !historyError &&
              reviews.length === 0 && (
                <div className="empty-state">
                  <span className="empty-icon">◷</span>
                  <strong>No review history yet.</strong>
                  <p>Completed PR reviews will appear here.</p>
                  <button
                    className="text-button"
                    type="button"
                    onClick={() => setActiveTab("auditor")}
                  >
                    Open PR Auditor ↗
                  </button>
                </div>
              )}

            {!historyLoading &&
              !historyError &&
              reviews.map((review) => (
                <article
                  className="history-card"
                  key={review.review_id}
                >
                  <div className="history-card-top">
                    <div className="history-card-title">
                      <span className="history-icon">⑂</span>
                      <div>
                        <h3>{review.pr_title}</h3>
                        <small>{review.review_id}</small>
                      </div>
                    </div>

                    <span
                      className={`verdict ${review.verdict.toLowerCase()}`}
                    >
                      {review.verdict}
                    </span>
                  </div>

                  <p className="history-risk">{review.risk_summary}</p>

                  <div className="history-meta">
                    <span>
                      <strong>CONFIDENCE</strong>
                      {(review.confidence * 100).toFixed(0)}%
                    </span>
                    <span>
                      <strong>PRECEDENTS</strong>
                      {review.violated_precedents.length}
                    </span>
                    <span>
                      <strong>FIXES</strong>
                      {review.fixes.length}
                    </span>
                    <span>
                      <strong>DATE</strong>
                      {new Date(review.created_at).toLocaleString()}
                    </span>
                  </div>

                  {review.violated_precedents.length > 0 && (
                    <div className="history-evidence">
                      <div className="evidence-heading">
                        <span>◈</span>
                        <strong>VIOLATED PRECEDENTS</strong>
                      </div>
                      <div className="precedent-tags">
                        {review.violated_precedents.map((id) => (
                          <span key={id}>{id}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {review.citation_quotes.length > 0 && (
                    <details className="history-details">
                      <summary>
                        <span>▤</span>
                        Historical evidence
                        <span className="details-arrow">＋</span>
                      </summary>
                      <div className="citation-list">
                        {review.citation_quotes.map((quote, index) => (
                          <blockquote key={index}>{quote}</blockquote>
                        ))}
                      </div>
                    </details>
                  )}

                  <div className="history-fixes">
                    <div className="evidence-heading">
                      <span>⚒</span>
                      <strong>FIX DECISIONS</strong>
                    </div>

                    {review.fixes.length === 0 && (
                      <p className="muted-copy">No fixes recorded.</p>
                    )}

                    {review.fixes.map((fix) => (
                      <div className="history-fix" key={fix.fix_id}>
                        <div className="fix-title-row">
                          <div>
                            <strong>{fix.title}</strong>
                            <small>{fix.fix_id}</small>
                          </div>
                          <span
                            className={`fix-status ${
                              fix.status || "proposed"
                            }`}
                          >
                            {(fix.status || "proposed").toUpperCase()}
                          </span>
                        </div>

                        <details className="diff-details">
                          <summary>View saved code diff</summary>
                          <pre>{fix.apply_diff}</pre>
                        </details>
                      </div>
                    ))}
                  </div>
                </article>
              ))}
          </>
        )}
      </section>
    </main>
  );
}

export default App;
