let csrf = "";

async function request(path, { method = "GET", body, params } = {}) {
  const qs = params ? "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString() : "";
  const res = await fetch(`/api${path}${qs}`, {
    method,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || data.detail || `Request failed (${res.status})`);
  return data;
}

export const api = {
  async me() {
    const d = await request("/me/");
    csrf = d.csrf;
    return d;
  },
  register: (username, password) => request("/auth/register/", { method: "POST", body: { username, password } }),
  login: (username, password) => request("/auth/login/", { method: "POST", body: { username, password } }),
  logout: () => request("/auth/logout/", { method: "POST" }),
  articles: (params) => request("/articles/", { params }),
  bookmark: (id) => request(`/articles/${id}/bookmark/`, { method: "POST" }),
  ask: (question) => request("/ask/", { method: "POST", body: { question } }),
  refresh: () => request("/refresh/", { method: "POST" }),
};
