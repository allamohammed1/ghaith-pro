/* Line icons on action tiles. No data is created or changed. */
(() => {
  // Line icons drawn for this project, replacing the emoji on action tiles.
  const ICONS = {"🏢": "M4 21V6l8-3 8 3v15M2 21h20M9 9h1M14 9h1M9 13h1M14 13h1M10 21v-4h4v4",
    "👤": "M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 4-6 8-6s8 2 8 6M19 5v5M16.500 7.500h5",
    "🔐": "M6 11h12v10H6zM8 11V8a4 4 0 018 0v3M12 15v3", "🔁": "M4 8h14l-4-4M20 16H6l4 4",
    "📍": "M12 22s-7-6-7-12a7 7 0 0114 0c0 6-7 12-7 12zM12 13a3 3 0 100-6 3 3 0 000 6z",
    "🔑": "M8 15a5 5 0 100-10 5 5 0 000 10zM12 12l9 9M17 17l3-3",
    "🤲": "M12 9c-2-4-8-2-5 2l5 4 5-4c3-4-3-6-5-2zM3 15l4 5h10l4-5", "📦": "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9",
    "✅": "M12 21a9 9 0 100-18 9 9 0 000 18zM8 12l3 3 5-6", "❌": "M12 21a9 9 0 100-18 9 9 0 000 18zM9 9l6 6M15 9l-6 6",
    "🚚": "M2 6h11v10H2zM13 10h4l4 3v3h-8M6 19a2 2 0 100-4 2 2 0 000 4zM17 19a2 2 0 100-4 2 2 0 000 4z",
    "🤝": "M3 8l4-3 5 3 5-3 4 3-4 8-5 4-5-4zM12 8l-3 4 3 1 4-3", "🚫": "M12 21a9 9 0 100-18 9 9 0 000 18zM6 6l12 12"};
  function icons(scope) {
    scope.querySelectorAll(".tile[data-pic]:not(.has-holo)").forEach(tile => {
      const d = ICONS[tile.dataset.pic];
      if (!d) return;
      const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
      svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("class", "holo"); svg.setAttribute("aria-hidden", "true");
      path.setAttribute("d", d); svg.append(path); tile.classList.add("has-holo"); tile.prepend(svg);  // keep data-pic: guide.js re-adds it
    });
  }
  const view = document.getElementById("view");
  new MutationObserver(() => icons(view)).observe(view, {childList: true, subtree: true});
})();
