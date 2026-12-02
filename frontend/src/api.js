// All calls to the FastAPI back end live here (see api_contract.md).
const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function getJson(path) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`);
  } catch {
    throw new Error(
      `Can't reach the API at ${API_URL}. Check that the back end is running. If it's hosted on a free plan, it may be waking up: try again in a minute.`
    );
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 404) {
      throw new Error("No recommendations for this user ID. Only users with 3 or more ratings have recommendations; check the ID or pick a demo user.");
    }
    throw new Error(body.detail || `The API answered with status ${response.status}.`);
  }
  return body;
}

export async function getRecommendations(userId) {
  const started = performance.now();
  const data = await getJson(`/recommendations/${encodeURIComponent(userId)}`);
  return { ...data, round_trip_ms: performance.now() - started };
}
