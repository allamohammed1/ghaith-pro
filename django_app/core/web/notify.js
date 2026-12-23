/* Notifications: reads /api/v1/notifications. Only the id of the last read event is kept in the browser. */
(() => {
  const bell = document.getElementById("bell"), badge = bell.querySelector("b");
  const box = document.createElement("dialog");
  box.setAttribute("aria-labelledby", "notes-title");
  document.body.append(box);
  const NAMES = {receive_stock: ["استلام مخزون", "Stock received"], write_off: ["شطب مخزون", "Stock written off"],
    set_verified: ["تغيّر توثيق المنظمة", "Verification changed"]};
  const label = a => (EVENTS[a] || NAMES[a] || ["تحديث إداري", "Admin update"])[lang === "ar" ? 0 : 1];
  let events = [], owner = null;
  const key = () => "ghaith-read:" + owner;
  const read = () => { try { return Number(localStorage.getItem(key())) || 0; } catch { return 0; } };
  function count() {
    const n = events.filter(e => e.id > read()).length;
    badge.textContent = n || "";
    bell.setAttribute("aria-label", tr("التنبيهات", "Alerts") + (n ? tr("، غير المقروء: ", ", unread: ") + n : ""));
  }
  async function refresh() {
    if (!token) { events = []; owner = null; badge.textContent = ""; if (box.open) box.close(); return; }
    try {
      const me = await api("me"), list = await api("notifications");
      owner = me.username; events = list; count();
    } catch { /* the page already reports a lost connection or an ended session */ }
  }
  bell.onclick = async () => {
    await refresh();
    const title = el("h2", tr("التنبيهات", "Alerts")); title.id = "notes-title";
    const list = el("ul"); list.className = "feed";
    for (const e of events) {
      const item = el("li");
      item.append(el("strong", label(e.action) + (e.request_id_ref ? " #" + e.request_id_ref : "")), el("small", when(e.at)));
      list.append(item);
    }
    const shut = el("button", tr("إغلاق", "Close")); shut.type = "button"; shut.onclick = () => box.close();
    box.replaceChildren(title, events.length ? list : el("p", token ? t("empty") : tr("سجّل الدخول أولاً", "Sign in first")), shut);
    box.showModal();
    if (events.length) { try { localStorage.setItem(key(), events[0].id); } catch { /* private mode */ } count(); }
  };
  let last = null;  // refresh right after sign-in or sign-out, then every 15 seconds
  setInterval(() => { if (token !== last) { last = token; refresh(); } }, 1000);
  setInterval(() => { if (!document.hidden) refresh(); }, 15000);
})();
