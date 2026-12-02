import { useState } from "react";
import { getRecommendations } from "./api.js";

// Demo users checked by the team (model handoff, step 6): each gets sensible recommendations
const DEMO_USERS = [
  { id: "AE22CFXT3QZKUQJORVTGL3VQXAAA", label: "Nintendo 3DS owner" },
  { id: "AE22323PICKFDFFMANILNBTZYXUA", label: "PC gaming keyboard buyer" },
  { id: "AE222HFZDH6BPTYFOUWGGU63YSIQ", label: "Xbox owner" },
];

const formatPrice = (price) => (price == null ? "Price unavailable" : `$${price.toFixed(2)}`);

function Stars({ value }) {
  const full = Math.round(value);
  return (
    <span className="stars" aria-label={`Rated ${value} out of 5`}>
      {"★".repeat(full)}
      <span className="stars-empty">{"★".repeat(5 - full)}</span>
    </span>
  );
}

function ProductImage({ src, title }) {
  const [failed, setFailed] = useState(false);
  if (!src || failed) {
    return <div className="thumb thumb-empty" aria-hidden="true" />;
  }
  return <img className="thumb" src={src} alt="" loading="lazy" onError={() => setFailed(true)} title={title} />;
}

export default function App() {
  const [userId, setUserId] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function load(id) {
    const clean = id.trim();
    if (!clean) {
      setError("Enter a user ID, or pick one of the demo users.");
      return;
    }
    setUserId(clean);
    setLoading(true);
    setError("");
    try {
      setResult(await getRecommendations(clean));
    } catch (e) {
      setResult(null);
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const demoLabel = result && DEMO_USERS.find((d) => d.id === result.user_id)?.label;

  return (
    <div className="page">
      <header className="masthead">
        <h1>Game Picks</h1>
        <p className="lede">
          Video game and accessory recommendations, learned by Spark from over a million Amazon ratings.
        </p>
      </header>

      <form
        className="search"
        onSubmit={(e) => {
          e.preventDefault();
          load(userId);
        }}
      >
        <label htmlFor="user-id">Amazon user ID</label>
        <div className="search-row">
          <input
            id="user-id"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="e.g. AE222HFZDH6BPTYFOUWGGU63YSIQ"
            autoComplete="off"
            spellCheck="false"
          />
          <button type="submit" disabled={loading}>
            {loading ? "Loading…" : "Show recommendations"}
          </button>
        </div>
        <div className="samples">
          <span>Try a demo user:</span>
          {DEMO_USERS.map((d) => (
            <button type="button" key={d.id} className="sample" onClick={() => load(d.id)} title={d.id}>
              {d.label}
            </button>
          ))}
        </div>
      </form>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {!result && !error && (
        <p className="empty">Pick a demo user above to see what the model recommends for them.</p>
      )}

      {result && (
        <main className="results" aria-live="polite">
          <aside className="history">
            <h2>Rated before</h2>
            <p className="hint">
              {result.rated_total} {result.rated_total === 1 ? "product" : "products"} this user rated on Amazon
              {result.rated_total > result.rated.length && ` (first ${result.rated.length} shown)`}.
            </p>
            <ul>
              {result.rated.map((p) => (
                <li key={p.parent_asin}>
                  <span className="history-title">{p.title || p.parent_asin}</span>
                  <Stars value={p.rating} />
                </li>
              ))}
            </ul>
          </aside>

          <section className="picks">
            <div className="picks-head">
              <div>
                <h2>Recommended for this user{demoLabel && ` (${demoLabel})`}</h2>
                <p className="hint">Ranked best first. Products the user already rated are never recommended.</p>
              </div>
              <p className="timing">
                Answered in {Math.round(result.round_trip_ms)} ms (database lookup {result.db_lookup_ms.toFixed(1)} ms)
              </p>
            </div>
            <ol>
              {result.recommendations.map((r) => (
                <li key={r.parent_asin} className={r.rank === 1 ? "pick top" : "pick"}>
                  <span className="rank">{r.rank}</span>
                  <ProductImage src={r.image_url} title={r.title} />
                  <div className="pick-body">
                    <h3>{r.title || r.parent_asin}</h3>
                    <p className="pick-meta">
                      <span className={r.price == null ? "no-price" : "price"}>{formatPrice(r.price)}</span>
                      {r.average_rating != null && <span>Amazon rating {r.average_rating.toFixed(1)} out of 5</span>}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </main>
      )}

      <footer className="foot">
        Recommendations are pre-computed with Spark MLlib (ALS) and served from MongoDB Atlas.
      </footer>
    </div>
  );
}
