
const API_BASE_URL = "http://127.0.0.1:8000";

export type Incident = {
  id: number;
  title: string;
  description: string;
  root_cause: string | null;
  resolution: string | null;
  repository: string | null;
  resolved: boolean;
};

export type IncidentCreate = {
  title: string;
  description: string;
  root_cause?: string | null;
  resolution?: string | null;
  repository?: string | null;
};

export type ReviewRequest = {
  repo_id: string;
  pr_title: string;
  diff_text: string;
  author: string;
  source: string;
};

export type Fix = {
  fix_id: string;
  rank: number;
  confidence: number;
  title: string;
  rationale: string;
  avoids_precedents: string[];
  introduces_risk: string[];
  apply_diff: string;
  verification: {
    passed: boolean;
    checks: string[];
  };
  estimated_effort: string;
  files_touched: string[];
};

export type Review = {
  review_id: string;
  verdict: string;
  confidence: number;
  risk_summary: string;
  violated_precedents: string[];
  flaky_test_warnings: string[];
  citation_quotes: string[];
  fixes: Fix[];
};

export type ReviewHistory = Review & {
  pr_title: string;
  created_at: string;
};

export async function getIncidents(): Promise<Incident[]> {
  const response = await fetch(`${API_BASE_URL}/incidents/`);
  if (!response.ok) throw new Error("Failed to retrieve incidents");
  return response.json();
}

export async function createIncident(
  incident: IncidentCreate
): Promise<Incident> {
  const response = await fetch(`${API_BASE_URL}/incidents/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(incident),
  });
  if (!response.ok) throw new Error("Failed to create incident");
  return response.json();
}

export async function reviewPullRequest(
  request: ReviewRequest
): Promise<Review> {
  const response = await fetch(`${API_BASE_URL}/api/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error("PR review failed");
  return response.json();
}

export async function getReviewHistory(): Promise<ReviewHistory[]> {
  const response = await fetch(`${API_BASE_URL}/api/reviews`);
  if (!response.ok) throw new Error("Failed to retrieve review history");
  return response.json();
}

export async function acceptFix(
  review_id: string,
  fix_id: string
) {
  const response = await fetch(`${API_BASE_URL}/api/fix/accept`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ review_id, fix_id }),
  });
  if (!response.ok) throw new Error("Failed to accept fix");
  return response.json();
}

export async function rejectFix(
  review_id: string,
  fix_id: string,
  rationale: string
) {
  const response = await fetch(`${API_BASE_URL}/api/fix/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ review_id, fix_id, rationale }),
  });
  if (!response.ok) throw new Error("Failed to reject fix");
  return response.json();
}
