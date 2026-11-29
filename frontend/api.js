function getToken()   { return localStorage.getItem("access_token"); }
function setToken(t)  { localStorage.setItem("access_token", t); }
function clearToken() { localStorage.removeItem("access_token"); localStorage.removeItem("user"); }
function currentUser() {
  try { return JSON.parse(localStorage.getItem("user")); } catch (_) { return null; }
}

async function apiFetch(path, opts) {
  opts = opts || {};
  const method = opts.method || "GET";
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = "Bearer " + token;

  try {
    const res = await fetch(window.API_BASE + path, {
      method: method, headers: headers, body: opts.body ? JSON.stringify(opts.body) : null,
    });
    let data = {};
    try { data = await res.json(); } catch (_) {}
    if (res.status === 401) {
      clearToken();
      if (!location.pathname.endsWith("index.html") && location.pathname !== "/") { location.href = "index.html"; }
    }
    return { ok: res.ok, status: res.status, data: data };
  } catch (err) {
    return { ok: false, status: 0, data: { error: "Network error: " + err.message } };
  }
}