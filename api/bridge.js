// Temporary private 2020 view. Keep the public HTML on disk synthetic.
const key = location.hash.slice(1);
history.replaceState(null, "", "/");
async function request(path) {
  const response = await fetch(path, {
    cache: "no-store",
    headers: { "X-Finlens": key },
  });
  if (!response.ok) throw Error("Snapshot unavailable");
  return response.json();
}
const payload = await request("/v1/compare");
const dates = payload.dates,
  N = dates.length - 1;
const tracks = ["HiTec", "Utils", "Basket"].map((code) => payload.series[code]);
const rows = dates.map((_, i) =>
  tracks.map((t) => (i === 0 ? 0 : t.growth[i] / t.growth[i - 1] - 1)),
);
const info = payload.source;
const source = document.querySelector("footer span");
source.textContent =
  info.mode === "private"
    ? "Kenneth R. French Data Library · October 2026 vintage · 2000–2025 · 34 monthly checks unresolved"
    : "Synthetic test · No market observations";
document.querySelector(".badge").textContent =
  info.mode === "private" ? "Private history" : "Synthetic test";
const statusLine = document.getElementById("status");
statusLine.textContent =
  "Verified " + new Date(info.validated).toLocaleString();
const warning = document.createElement("div");
warning.setAttribute("role", "alert");
warning.style.cssText = "color:var(--b);padding:6px 0";
document.querySelector("main").prepend(warning);
setInterval(async () => {
  try {
    const state = await request("/v1/status");
    warning.textContent =
      state.stale || state.validated !== info.validated
        ? "Source files changed. Showing the last verified snapshot. Restart to validate again."
        : "";
  } catch {
    warning.textContent =
      "Connection lost. Showing the last verified snapshot.";
  }
}, 15000);
