
import { useState, type FormEvent } from "react";
import {
  reviewPullRequest,
  acceptFix,
  rejectFix,
  type Review,
} from "../api";

export default function PRAuditor() {
  const [repoId, setRepoId] = useState("demo-repo");
  const [prTitle, setPrTitle] = useState("");
  const [author, setAuthor] = useState("");
  const [diffText, setDiffText] = useState("");
  const [review, setReview] = useState<Review | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState("");
  const [rejectionRationale, setRejectionRationale] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    setReview(null);

    try {
      const result = await reviewPullRequest({
        repo_id: repoId,
        pr_title: prTitle,
        diff_text: diffText,
        author,
        source: "web",
      });
      setReview(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "PR review failed."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleAccept(fixId: string) {
    if (!review) return;

    setActionLoading(fixId);
    setError("");
    setMessage("");

    try {
      await acceptFix(review.review_id, fixId);
      setMessage(`Fix ${fixId} accepted and recorded in memory.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not accept fix."
      );
    } finally {
      setActionLoading("");
    }
  }

  async function handleReject(fixId: string) {
    if (!review) return;

    if (!rejectionRationale.trim()) {
      setError("Please enter a reason before rejecting the fix.");
      return;
    }

    setActionLoading(fixId);
    setError("");
    setMessage("");

    try {
      await rejectFix(
        review.review_id,
        fixId,
        rejectionRationale.trim()
      );
      setMessage(`Fix ${fixId} rejected. The reason was recorded in memory.`);
      setRejectionRationale("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not reject fix."
      );
    } finally {
      setActionLoading("");
    }
  }

  return (
    <section className="pr-auditor">
      <div className="section-heading">
        <div>
          <p className="eyebrow">GROQ + HINDSIGHT INTELLIGENCE</p>
          <h2>Pull Request Auditor</h2>
        </div>
      </div>

      <p className="auditor-description">
        Submit a code diff. Precedent investigates historical incidents,
        checks architecture standards, and recommends verified fixes.
      </p>

      <form className="incident-form" onSubmit={handleReview}>
        <label>Repository ID</label>
        <input
          value={repoId}
          onChange={(e) => setRepoId(e.target.value)}
          required
        />

        <label>Pull Request Title</label>
        <input
          value={prTitle}
          onChange={(e) => setPrTitle(e.target.value)}
          placeholder="e.g. Add asynchronous order processing"
          required
        />

        <label>Author</label>
        <input
          value={author}
          onChange={(e) => setAuthor(e.target.value)}
          placeholder="Developer name"
        />

        <label>Git Diff</label>
        <textarea
          value={diffText}
          onChange={(e) => setDiffText(e.target.value)}
          placeholder={"Paste your Git diff here...\n\ndiff --git a/..."}
          rows={12}
          required
        />

        <button type="submit" disabled={loading}>
          {loading ? "Investigating with AI..." : "Run Architecture Review"}
        </button>
      </form>

      {error && <p className="disconnected">{error}</p>}
      {message && <p className="connected">{message}</p>}

      {review && (
        <div className="review-result">
          <div className="review-heading">
            <div>
              <p className="eyebrow">REVIEW RESULT</p>
              <h2>{review.verdict}</h2>
            </div>
            <span className={`verdict ${review.verdict.toLowerCase()}`}>
              {review.verdict}
            </span>
          </div>

          <p><strong>Review ID:</strong> {review.review_id}</p>
          <p>
            <strong>Confidence:</strong>{" "}
            {(review.confidence * 100).toFixed(0)}%
          </p>
          <p>{review.risk_summary}</p>

          <h3>Violated Precedents</h3>
          {review.violated_precedents.length ? (
            <ul>
              {review.violated_precedents.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          ) : (
            <p>No violated precedents returned.</p>
          )}

          <h3>Historical Citations</h3>
          {review.citation_quotes.map((quote, index) => (
            <blockquote key={index}>{quote}</blockquote>
          ))}

          <h3>Flaky Test Warnings</h3>
          {review.flaky_test_warnings.length ? (
            <ul>
              {review.flaky_test_warnings.map((warning, index) => (
                <li key={index}>{warning}</li>
              ))}
            </ul>
          ) : (
            <p>No flaky test warnings returned.</p>
          )}

          <h3>Recommended Fixes</h3>

          {review.fixes.length === 0 && (
            <p>No fixes were returned for this review.</p>
          )}

          {review.fixes.map((fix) => (
            <article className="fix-card" key={fix.fix_id}>
              <div className="fix-header">
                <h4>{fix.title}</h4>
                <span
                  className={
                    fix.verification.passed
                      ? "connected"
                      : "disconnected"
                  }
                >
                  {fix.verification.passed ? "Verified" : "Not verified"}
                </span>
              </div>

              <p>{fix.rationale}</p>
              <p>
                <strong>Confidence:</strong>{" "}
                {(fix.confidence * 100).toFixed(0)}%
              </p>
              <p><strong>Effort:</strong> {fix.estimated_effort}</p>
              <p>
                <strong>Avoids:</strong>{" "}
                {fix.avoids_precedents.join(", ") || "Not specified"}
              </p>

              <details>
                <summary>View proposed code diff</summary>
                <pre>{fix.apply_diff}</pre>
              </details>

              {fix.verification.checks.map((check, index) => (
                <p key={index} className="verification-check">
                  {check}
                </p>
              ))}

              <div className="fix-actions">
                <button
                  type="button"
                  disabled={actionLoading !== ""}
                  onClick={() => handleAccept(fix.fix_id)}
                >
                  {actionLoading === fix.fix_id
                    ? "Saving..."
                    : "Accept Fix"}
                </button>

                <input
                  type="text"
                  value={rejectionRationale}
                  onChange={(e) =>
                    setRejectionRationale(e.target.value)
                  }
                  placeholder="Reason for rejecting this fix"
                />

                <button
                  type="button"
                  disabled={actionLoading !== ""}
                  onClick={() => handleReject(fix.fix_id)}
                >
                  Reject Fix
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
