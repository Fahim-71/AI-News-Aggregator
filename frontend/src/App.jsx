import { useEffect, useState, useCallback } from "react";
import { api } from "./api.js";

function fmt(d) {
  return d ? new Date(d).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "";
}

function AuthModal({ onClose, onUser }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const d = await (mode === "login" ? api.login : api.register)(username, password);
      await api.me(); // refresh CSRF token after session change
      onUser(d.user);
      onClose();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="overlay" onClick={onClose}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
        <h3>{mode === "login" ? "Sign in" : "Create account"}</h3>
        {error && <div className="alert err">{error}</div>}
        <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} required autoFocus />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <button className="btn navy">{mode === "login" ? "Sign in" : "Register"}</button>
        <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "No account? Register" : "Have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}

function Card({ a, user, onBookmark, onNeedLogin }) {
  return (
    <article className="card">
      {a.image_url ? (
        <img src={a.image_url} alt="" loading="lazy" referrerPolicy="no-referrer" />
      ) : (
        <div className="noimg">{(a.source || "NEWS").slice(0, 24).toUpperCase()}</div>
      )}
      <div className="body">
        <div className="meta">
          {a.source} · {fmt(a.published_at)}
        </div>
        <h4 className="headline">
          <a href={a.url} target="_blank" rel="noopener noreferrer">{a.title}</a>
        </h4>
        {a.ai_summary ? (
          <>
            <p className="summary">{a.ai_summary}</p>
            <div className="chips">
              <span className="chip cat">{a.ai_category}</span>
              <span className={`chip ${a.ai_sentiment}`}>{a.ai_sentiment}</span>
              {a.ai_topics.map((t) => (
                <span key={t} className="chip topic">#{t}</span>
              ))}
            </div>
          </>
        ) : (
          <>
            <p className="meta">{a.content.slice(0, 160)}</p>
            <div className="chips"><span className="chip neutral">Awaiting AI analysis</span></div>
          </>
        )}
        <button className={`save ${a.bookmarked ? "on" : ""}`} onClick={() => (user ? onBookmark(a) : onNeedLogin())}>
          {a.bookmarked ? "★ Saved" : "☆ Save"}
        </button>
      </div>
    </article>
  );
}

function Headlines({ user, categories, onNeedLogin }) {
  const [filters, setFilters] = useState({ q: "", category: "", sentiment: "" });
  const [saved, setSaved] = useState(false);
  const [data, setData] = useState({ count: 0, results: [] });
  const [loading, setLoading] = useState(true);
  const [note, setNote] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await api.articles({ ...filters, bookmarked: saved ? "1" : "" }));
    } catch (e) {
      setNote({ type: "err", text: e.message });
    }
    setLoading(false);
  }, [filters, saved]);

  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  async function toggle(a) {
    const r = await api.bookmark(a.id);
    setData((d) => ({
      ...d,
      results: saved && !r.bookmarked ? d.results.filter((x) => x.id !== a.id) : d.results.map((x) => (x.id === a.id ? { ...x, bookmarked: r.bookmarked } : x)),
    }));
  }

  async function refresh() {
    if (!user) return onNeedLogin();
    setNote({ type: "ok", text: "Fetching news…" });
    try {
      const r = await api.refresh();
      setNote({ type: r.warning ? "warn" : "ok", text: `Fetched ${r.new} new, analyzed ${r.analyzed}.${r.warning ? " " + r.warning : ""}` });
      load();
    } catch (e) {
      setNote({ type: "err", text: e.message });
    }
  }

  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });

  return (
    <>
      <div className="toolbar">
        <input placeholder="Search headlines…" value={filters.q} onChange={set("q")} />
        <select value={filters.category} onChange={set("category")}>
          <option value="">All sections</option>
          {categories.map((c) => <option key={c} value={c}>{c[0].toUpperCase() + c.slice(1)}</option>)}
        </select>
        <select value={filters.sentiment} onChange={set("sentiment")}>
          <option value="">Any tone</option>
          <option value="positive">Positive</option>
          <option value="neutral">Neutral</option>
          <option value="negative">Negative</option>
        </select>
        <button className={`btn ${saved ? "navy" : "ghost"}`} onClick={() => (user ? setSaved(!saved) : onNeedLogin())}>
          ★ Saved
        </button>
        <button className="btn gold" onClick={refresh}>Fetch news &amp; run AI</button>
      </div>
      {note && <div className={`alert ${note.type}`}>{note.text}</div>}
      <div className="count">{loading ? "Loading…" : `${data.count} articles`}</div>
      <div className="grid">
        {data.results.map((a) => (
          <Card key={a.id} a={a} user={user} onBookmark={toggle} onNeedLogin={onNeedLogin} />
        ))}
      </div>
      {!loading && data.results.length === 0 && <p className="meta">No articles found.</p>}
    </>
  );
}

function Ask() {
  const [q, setQ] = useState("");
  const [res, setRes] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setRes(null);
    try {
      setRes(await api.ask(q));
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  return (
    <div className="ask">
      <h3>Ask the news</h3>
      <p className="meta">Answers are generated from the articles in the database, with citations.</p>
      <form onSubmit={submit} className="askform">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. What is happening in tech today?" required />
        <button className="btn navy" disabled={busy}>{busy ? "Thinking…" : "Ask AI"}</button>
      </form>
      {error && <div className="alert err">{error}</div>}
      {res && (
        <div className="answer">
          <p>{res.answer}</p>
          <ol className="sources">
            {res.sources.map((s) => (
              <li key={s.id}><a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a></li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [categories, setCategories] = useState([]);
  const [page, setPage] = useState("news");
  const [showAuth, setShowAuth] = useState(false);

  useEffect(() => {
    api.me().then((d) => {
      setUser(d.user);
      setCategories(d.categories);
    });
  }, []);

  async function logout() {
    await api.logout();
    await api.me();
    setUser(null);
  }

  return (
    <>
      <header className="masthead">
        <div className="wrap bar">
          <div>
            <div className="brand">The AI Daily</div>
            <div className="tag">Intelligent news aggregation</div>
          </div>
          <nav>
            <button className={`navbtn ${page === "news" ? "active" : ""}`} onClick={() => setPage("news")}>Headlines</button>
            <button className={`navbtn ${page === "ask" ? "active" : ""}`} onClick={() => setPage("ask")}>Ask the news</button>
            {user ? (
              <>
                <span className="who">{user.username}</span>
                <button className="btn ghost sm" onClick={logout}>Sign out</button>
              </>
            ) : (
              <button className="btn gold sm" onClick={() => setShowAuth(true)}>Sign in</button>
            )}
          </nav>
        </div>
      </header>
      <main className="wrap">
        {page === "news" ? <Headlines user={user} categories={categories} onNeedLogin={() => setShowAuth(true)} /> : <Ask />}
      </main>
      <footer className="foot">Summaries and analysis generated by AI. Always verify with the original source.</footer>
      {showAuth && <AuthModal onClose={() => setShowAuth(false)} onUser={setUser} />}
    </>
  );
}
