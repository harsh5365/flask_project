// Only the appearance preference is shared across the two local ports.
try {
  const match = document.cookie.match(/(?:^|;\s*)prompthive-theme=(dark|light)(?:;|$)/);
  if (match) document.documentElement.dataset.theme = match[1];
} catch {
  // CSS follows system appearance when cookies are unavailable.
}
