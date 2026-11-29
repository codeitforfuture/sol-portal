async function handleLogin(e) {
  e.preventDefault();
  const emailEl = document.getElementById("email");
  const passEl  = document.getElementById("password");
  const btn     = document.getElementById("loginBtn");
  const err     = document.getElementById("loginError");

  err.textContent = "";
  const original = btn.textContent;
  btn.disabled = true; btn.textContent = "Signing in…";

  try {
    const res = await apiFetch("/auth/login", {
      method: "POST",
      body: { email: emailEl.value.trim(), password: passEl.value },
    });
    if (!res.ok) { err.textContent = (res.data && res.data.error) || "Login failed"; return; }
    setToken(res.data.access_token);
    localStorage.setItem("user", JSON.stringify(res.data.user));
    const dest = { TIC: "admin.html", INTERNAL: "faculty.html", EXTERNAL: "faculty.html", PRINCIPAL: "principal.html" }[res.data.user.role] || "index.html";
    location.href = dest;
  } finally {
    btn.disabled = false; btn.textContent = original;
  }
}

function logout() { clearToken(); location.href = "index.html"; }

function guard(roles) {
  const user = currentUser();
  if (!user || !getToken()) { location.href = "index.html"; return null; }
  if (roles && roles.indexOf(user.role) === -1) {
    alert("You are not authorised to view this page."); location.href = "index.html"; return null;
  }
  return user;
}

document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("loginForm");
  if (form) form.addEventListener("submit", handleLogin);
});