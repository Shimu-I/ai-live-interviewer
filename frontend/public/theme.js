// Runs before anything is drawn, so a dark-mode page never flashes white.
try {
  const saved = localStorage.getItem("theme");
  const dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
} catch {
  // Storage can be blocked; the page then starts in light colours.
}
