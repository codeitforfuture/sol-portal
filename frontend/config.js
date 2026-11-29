(function () {
  const host = location.hostname;
  const isLocal = !host || host === "localhost" || host === "127.0.0.1" || host === "[::1]";
  window.API_BASE = isLocal
    ? "http://127.0.0.1:5000/api"
    : "https://YOUR-RENDER-URL.onrender.com/api"; // We will edit this later during deployment
})();