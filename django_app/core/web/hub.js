/* Home panel linked to the Agent Center. Agents run only when the user taps. */
(() => {
  const root = document.getElementById("view");
  const make = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
  function add() {
    const cols = root.querySelector(".cols");
    if (!cols || cols.querySelector(".hub")) return;
    const panel = make("div", "", "panel hub"), button = make("button", "افحص الآن"), out = make("div");
    const more = make("a", "مركز الوكلاء ←"); more.href = "/agents";
    out.setAttribute("aria-live", "polite"); button.type = "button";
    button.onclick = async () => {
      button.disabled = true; out.replaceChildren(make("p", "جارٍ الفحص…"));
      try {
        const res = await fetch("/api/v1/agents/run_all", {method: "POST", headers: {Authorization: "Token " + sessionStorage.getItem("token")}});
        if (!res.ok) throw new Error(res.status);
        const runs = await res.json(), all = runs.flatMap(r => r.findings), failed = runs.filter(r => !r.ok).length;
        const urgent = all.filter(f => f.level !== "info").sort((a, b) => (a.level !== "bad") - (b.level !== "bad"));
        out.replaceChildren(make("p", "الوكلاء الذين عملوا: " + (runs.length - failed) + (failed ? "، وفشل منهم: " + failed : "") + " · ملاحظات تحتاج انتباهك: " + urgent.length),
          ...urgent.slice(0, 4).map(f => make("p", f.text, f.level)));
      } catch { out.replaceChildren(make("p", "تعذر الفحص. حاول مرة أخرى.", "bad")); }
      button.disabled = false;
    };
    panel.append(make("h2", "مساعد العمليات (قواعد ثابتة)"), button, out, more);
    cols.prepend(panel);
  }
  new MutationObserver(add).observe(root, {childList: true, subtree: true}); add();
})();
