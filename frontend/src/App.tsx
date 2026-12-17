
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

  const [activeTab, setActiveTab] = useState<
    "overview" | "auditor" | "history"
  >("overview");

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
        if (!response.ok) throw new Error("Backend unavailable");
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

      setSuccess("Incident successfully recorded!");
      await loadIncidents();
    } catch {
      setError("Could not save the incident. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="dashboard">
      <aside className="sidebar">
        <h2>◈ Precedent</h2>
        <p className="tagline">AI Architecture Guardian</p>

        <nav>
          <div
            className={`nav-item ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            Overview
          </div>

          <div
            className={`nav-item ${activeTab === "auditor" ? "active" : ""}`}
            onClick={() => setActiveTab("auditor")}
          >
            PR Auditor
          </div>

          <div
            className={`nav-item ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            Review History
          </div>

          <div className="nav-item">Incidents</div>
          <div className="nav-item">Architecture Rules</div>
          <div className="nav-item">Repository</div>
          <div className="nav-item">Settings</div>
        </nav>

        <div className="sidebar-footer">
          PREVENT REPEATED MISTAKES
        </div>
      </aside>

      <section className="main-content">
        {activeTab === "auditor" ? (
          <>
            <header className="topbar">
              <div>
                <p className="eyebrow">ARCHITECTURE INTELLIGENCE</p>
                <h1>PR Auditor</h1>
              </div>
              <div className="status-pill">
                <span className="status-dot" />
                {health ? "System Online" : "Backend Offline"}
              </div>
            </header>
            <PRAuditor />
          </>
        ) : activeTab === "history" ? (
          <>
            <header className="topbar">
              <div>
                <p className="eyebrow">ENGINEERING MEMORY</p>
                <h1>Review History</h1>
              </div>
              <div className="status-pill">
                <span className="status-dot" />
                {health ? "System Online" : "Backend Offline"}
              </div>
            </header>

            <section className="welcome">
              <p className="eyebrow">HISTORICAL PR REVIEWS</p>
              <h2>Learn from every decision.</h2>
              <p>
                Review previous architecture decisions, historical
                precedents, and accepted or rejected fixes.
              </p>
            </section>

            <section className="stats">
              <article className="stat-card">
                <span>Total Reviews</span>
                <strong>{reviews.length}</strong>
                <small>Saved PR reviews</small>
              </article>
              <article className="stat-card">
                <span>Blocked Reviews</span>
                <strong>
                  {reviews.filter((r) => r.verdict === "BLOCKED").length}
                </strong>
                <small>Reviews blocked by precedents</small>
              </article>
              <article className="stat-card">
                <span>Accepted Fixes</span>
                <strong>
                  {reviews.reduce(
                    (total, review) =>
                      total +
                      review.fixes.filter(
                        (fix) => fix.status === "accepted"
                      ).length,
                    0
                  )}
                </strong>
                <small>Fix decisions recorded</small>
              </article>
            </section>

            <section className="incidents-section">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">SAVED DECISIONS</p>
                  <h2>Previous Reviews</h2>
                </div>
                <button
                  type="button"
                  onClick={() => void loadReviewHistory()}
                  disabled={historyLoading}
                >
                  {historyLoading ? "Refreshing..." : "Refresh"}
                </button>
              </div>

              {historyLoading && <p>Loading review history...</p>}
              {historyError && (
                <p className="disconnected">{historyError}</p>
              )}

              {!historyLoading &&
                !historyError &&
                reviews.length === 0 && (
                  <p>No reviews recorded yet.</p>
                )}

              {!historyLoading &&
                !historyError &&
                reviews.map((review) => (
                  <article
                    className="incident-card"
                    key={review.review_id}
                  >
                    <div className="incident-header">
                      <h3>{review.pr_title}</h3>
                      <span
                        className={`verdict ${review.verdict.toLowerCase()}`}
                      >
                        {review.verdict}
                      </span>
                    </div>

                    <p>
                      <strong>Review ID:</strong> {review.review_id}
                    </p>
                    <p>
                      <strong>Confidence:</strong>{" "}
                      {(review.confidence * 100).toFixed(0)}%
                    </p>
                    <p>{review.risk_summary}</p>
                    <p>
                      <strong>Created:</strong>{" "}
                      {new Date(review.created_at).toLocaleString()}
                    </p>

                    <div className="incident-details">
                      <div>
                        <strong>Violated Precedents</strong>
                        <p>
                          {review.violated_precedents.join(", ") || "None"}
                        </p>
                      </div>
                      <div>
                        <strong>Historical Citations</strong>
                        {review.citation_quotes.map((quote, index) => (
                          <p key={index}>{quote}</p>
                        ))}
                      </div>
                    </div>

                    <h4>Fix Decisions</h4>
                    {review.fixes.length === 0 && (
                      <p>No fixes recorded.</p>
                    )}

                    {review.fixes.map((fix) => (
                      <div key={fix.fix_id} className="fix-card">
                        <div className="fix-header">
                          <h4>{fix.title}</h4>
                          <span
                            className={
                              fix.status === "accepted"
                                ? "connected"
                                : fix.status === "rejected"
                                  ? "disconnected"
                                  : ""
                            }
                          >
                            {(fix.status || "proposed").toUpperCase()}
                          </span>
                        </div>
                        <details>
                          <summary>View saved code diff</summary>
                          <pre>{fix.apply_diff}</pre>
                        </details>
                      </div>
                    ))}
                  </article>
                ))}
            </section>
          </>
        ) : (
          <>
            <header className="topbar">
              <div>
                <p className="eyebrow">ARCHITECTURE INTELLIGENCE</p>
                <h1>Overview</h1>
              </div>
              <div className="status-pill">
                <span className="status-dot" />
                {health ? "System Online" : "Backend Offline"}
              </div>
            </header>

            <section className="welcome">
              <p className="eyebrow">WELCOME TO PRECEDENT</p>
              <h2>Build smarter. Don't repeat mistakes.</h2>
              <p>
                Your AI architecture guardian remembers past incidents,
                protects your engineering standards, and helps prevent
                recurring failures.
              </p>
            </section>

            <section className="stats">
              <article className="stat-card">
                <span>Recorded Incidents</span>
                <strong>{incidents.length}</strong>
                <small>Historical engineering knowledge</small>
              </article>
              <article className="stat-card">
                <span>Architecture Rules</span>
                <strong>3</strong>
                <small>Repository standards protected</small>
              </article>
              <article className="stat-card">
                <span>Prevented Regressions</span>
                <strong>
                  {reviews.filter((r) => r.verdict === "BLOCKED").length}
                </strong>
                <small>Blocked reviews in loaded history</small>
              </article>
            </section>

            {historyError && (
              <p className="disconnected">{historyError}</p>
            )}

            <section className="connection-card">
              <div>
                <p className="eyebrow">BACKEND CONNECTION</p>
                <h3>Precedent API</h3>
                <p>
                  {health
                    ? "Your backend is responding successfully."
                    : "Backend connection unavailable."}
                </p>
              </div>
              <span className={health ? "connected" : "disconnected"}>
                {health ? "● Connected" : "● Not connected"}
              </span>
            </section>

            <section className="incidents-section">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">ENGINEERING MEMORY</p>
                  <h2>Recent Incidents</h2>
                </div>
                <span>{incidents.length} recorded</span>
              </div>

              {loading && <p>Loading incidents...</p>}
              {error && <p className="disconnected">{error}</p>}
              {!loading && !error && incidents.length === 0 && (
                <p>No incidents recorded yet.</p>
              )}

              {!loading &&
                incidents.map((incident) => (
                  <article className="incident-card" key={incident.id}>
                    <div className="incident-header">
                      <h3>{incident.title}</h3>
                      <span className="incident-id">#{incident.id}</span>
                    </div>
                    <p>{incident.description}</p>
                    <div className="incident-details">
                      <div>
                        <strong>Root Cause</strong>
                        <p>{incident.root_cause || "Not recorded"}</p>
                      </div>
                      <div>
                        <strong>Resolution</strong>
                        <p>{incident.resolution || "Not recorded"}</p>
                      </div>
                    </div>
                    <div className="incident-footer">
                      <span>
                        Repository: {incident.repository || "Unknown"}
                      </span>
                      <span
                        className={
                          incident.resolved ? "connected" : "disconnected"
                        }
                      >
                        {incident.resolved ? "Resolved" : "Unresolved"}
                      </span>
                    </div>
                  </article>
                ))}
            </section>

            <section className="incident-form-section">
              <p className="eyebrow">EXPAND ENGINEERING MEMORY</p>
              <h2>Record a New Incident</h2>
              <p>Capture an engineering problem and its resolution.</p>

              <form
                onSubmit={handleCreateIncident}
                className="incident-form"
              >
                <label>Incident Title *</label>
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. API authentication failure"
                  required
                />

                <label>Description *</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe what happened..."
                  required
                  rows={3}
                />

                <label>Root Cause</label>
                <textarea
                  value={rootCause}
                  onChange={(e) => setRootCause(e.target.value)}
                  placeholder="What caused the problem?"
                  rows={2}
                />

                <label>Resolution</label>
                <textarea
                  value={resolution}
                  onChange={(e) => setResolution(e.target.value)}
                  placeholder="How was it fixed?"
                  rows={2}
                />

                <label>Repository</label>
                <input
                  value={repository}
                  onChange={(e) => setRepository(e.target.value)}
                  placeholder="e.g. my-project"
                />

                <button type="submit" disabled={saving}>
                  {saving ? "Saving..." : "Save Incident"}
                </button>

                {success && <p className="connected">{success}</p>}
                {error && <p className="disconnected">{error}</p>}
              </form>
            </section>

            <footer>
              PRECEDENT · VERSION 0.1.0 · LOCAL DEVELOPMENT
            </footer>
          </>
        )}
      </section>
    </main>
  );
}

export default App;
