// Runs before the page is drawn, so the wrong theme never flashes.
document.documentElement.dataset.theme = localStorage.theme || "dark";
