const AR = {set_region:"موقع مركز المنطقة",latitude:"خط العرض",longitude:"خط الطول",beneficiary:"مستفيد",reviewer:"مراجع",org:"منظمة",admin:"مدير",true:"نعم",false:"لا",username:"اسم المستخدم",password:"كلمة المرور",login:"دخول",logout:"خروج",category:"الصنف",quantity:"الكمية",
expires:"تاريخ الانتهاء",reason:"السبب",name:"الاسم",region:"المنطقة",role:"الدور",org_id:"رقم المنظمة",user_id:"رقم المستخدم",
active:"نشط",old_password:"كلمة المرور الحالية",new_password:"كلمة المرور الجديدة",submit:"طلب مساعدة",receive_stock:"استلام مخزون",
register_organization:"تسجيل منظمة",create_user:"إنشاء مستخدم",set_active:"تفعيل/تعطيل مستخدم",set_membership:"نقل مستخدم لمنظمة",
change_password:"تغيير كلمة المرور",approve:"موافقة",reject:"رفض",reallocate:"إعادة تخصيص",close:"إغلاق",cancel:"إلغاء",appeal:"اعتراض",
dispatch:"إرسال",confirm:"تأكيد التسليم",fail:"تعذر التسليم",confirm_return:"تأكيد الإرجاع",release:"تحرير الحجز",write_off:"شطب",
set_verified:"توثيق/إلغاء التوثيق",trace:"السجل",requests:"الطلبات",allocations:"التخصيصات",stocks:"المخزون",organizations:"المنظمات",
more:"المزيد",done:"تم",empty:"لا توجد بيانات",offline:"تعذر الاتصال. حدّث القائمة قبل إعادة المحاولة.",status:"الحالة",id:"الرقم",description:"وصف الحاجة",contact:"وسيلة التواصل",person__username:"المستفيد",request_id:"رقم الطلب",
available:"المتاح",written_off:"المشطوب",verified:"موثقة",
food:"غذاء",clothing:"ملابس",medical:"مستلزمات طبية",shelter:"مأوى",hygiene:"نظافة",education:"تعليم",other:"أخرى",
submitted:"قيد المراجعة",approved:"مقبول",rejected:"مرفوض",cancelled:"ملغى",closed:"مغلق",reserved:"محجوز",dispatched:"مُرسل",
delivered:"مُسلّم",failed:"متعذر",returned:"مُرجع",released:"محرر",
"nothing to reserve":"لا يوجد مخزون متاح للحجز","invalid transition":"الإجراء غير مسموح في الحالة الحالية",
"invalid credentials":"بيانات الدخول غير صحيحة","invalid or duplicate active request":"لديك طلب نشط لهذا الصنف",
"unknown region":"منطقة غير معروفة","username exists":"اسم المستخدم مستعمل، اختر اسماً آخر","organization exists":"هذه المنظمة مسجلة من قبل",
"region is required":"اكتب المنطقة","wrong password":"كلمة المرور الحالية غير صحيحة","cannot dispatch":"لا يمكن إرسال هذا التخصيص",
"quantity exceeds available stock":"الكمية أكبر من المتاح","cannot change your own account":"لا يمكنك تعطيل حسابك","another reviewer must decide an appeal":"يجب أن يبت في الاعتراض مراجع آخر"};
const LISTS = {beneficiary:["requests"],reviewer:["requests","allocations"],org:["allocations","stocks"],admin:["organizations"]};
const FORMS = {beneficiary:{submit:["category","quantity","description","contact"]},org:{receive_stock:["category","quantity","expires"]},reviewer:{},
admin:{register_organization:["name","region"],create_user:["username","password","role","region","org_id"],
set_active:["user_id","active","reason"],set_membership:["user_id","org_id"], set_region:["name","latitude","longitude","reason"]}};
let categories = [], lang = localStorage.getItem("lang") === "en" ? "en" : "ar", user = null, token = sessionStorage.getItem("token");
const EN = {person__username:"Beneficiary",request_id:"Request number",id:"Number",org_id:"Organization number",user_id:"User number",org:"Organization",offline:"Connection failed. Refresh the list before retrying.",empty:"No data",done:"Done"};
const t = k => lang === "ar" ? AR[k] || k : EN[k] || k.replaceAll("_", " ");
let drafts = {}, sent = null, renders = 0, lost = false;
const view = document.getElementById("view"), msg = document.getElementById("msg");
const el = (tag, text) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; return e; };

const tr = (ar, en) => lang === "ar" ? ar : en;
const EVENTS = {submit:["تم إرسال الطلب","Request sent"],approve:["تمت الموافقة على الطلب","Request approved"],
reserve:["تم حجز الكمية","Quantity reserved"],dispatched:["تم إرسال المساعدة","Aid dispatched"],dispatch:["تم إرسال المساعدة","Aid dispatched"],
delivered:["تم تأكيد التسليم","Delivery confirmed"],failed:["تعذر التسليم","Delivery failed"],returned:["أُرجعت الكمية","Goods returned"],
close:["أُغلق الطلب","Request closed"],reject:["رُفض الطلب","Request rejected"],cancel:["أُلغي الطلب","Request cancelled"],
appeal:["قُدّم اعتراض","Appeal filed"],reopen:["أعيد الطلب للمراجعة","Back in review"],release:["أُلغي حجز الكمية","Reservation released"],
reallocate:["أعيد تخصيص الكمية","Quantity reallocated"]};
const RISKY = ["reject","cancel","write_off","release","fail","set_active","set_verified","confirm","confirm_return","close","reallocate"];
const when = iso => new Intl.DateTimeFormat(lang === "ar" ? "ar-MA" : "en-GB", {dateStyle:"long", timeStyle:"short"}).format(new Date(iso));
function timeline(data) {
  const list = el("ol"); list.className = "timeline";
  for (const e of data.events) {
    const item = el("li");
    item.append(el("strong", EVENTS[e.action]?.[lang === "ar" ? 0 : 1] || tr("تحديث على الطلب","Request updated")),
      el("small", when(e.at) + " · " + tr("بواسطة: ","By: ") + t(e.actor__role)));
    if (e.reason && !["submit","set_verified"].includes(e.action)) item.append(el("span", tr("السبب: ","Reason: ") + e.reason));
    list.append(item);
  }
  return list;
}
let seen = "";
function drawSummary(box, data) {
  const sum = o => Object.values(o).reduce((x, y) => x + y, 0);
  const tile = (label, n, ic) => { const d = el("div"); d.append(icon(ic), el("b", n.toLocaleString("en")), el("span", label)); return d; };
  const tiles = [];
  if (user.role !== "org") tiles.push(tile(tr("إجمالي الطلبات", "Total requests"), sum(data.requests), "requests"),
    tile(tr("بانتظار المراجعة", "Awaiting review"), data.requests.submitted || 0, "manage"));
  if (user.role !== "beneficiary") tiles.push(tile(tr("التخصيصات", "Allocations"), sum(data.allocations), "allocations"),
    tile(tr("تسليمات مؤكدة", "Confirmed deliveries"), data.allocations.delivered || 0, "stocks"));
  if ("available" in data) tiles.push(tile(tr("وحدات متاحة", "Units in stock"), data.available, "stocks"));
  const panel = title => { const d = el("div"); d.className = "wide"; d.append(el("h2", title)); return d; };
  const alerts = panel(tr("التنبيهات المهمة", "Important alerts"));
  const found = [[tr("طلبات تنتظر المراجعة", "Requests to review"), data.requests.submitted], [tr("تسليمات متعذرة", "Failed deliveries"), data.allocations.failed]].filter(r => r[1]);
  for (const [label, n] of found) { const row = el("div"); row.className = "alert"; row.append(el("span", label), el("b", String(n))); alerts.append(row); }
  if (!found.length) alerts.append(el("p", tr("لا توجد تنبيهات", "No alerts")));
  const rate = sum(data.allocations) ? Math.round((data.allocations.delivered || 0) / sum(data.allocations) * 100) : 0;
  const state = panel(tr("إنجاز التسليم", "Delivery completion")), ring = el("div", rate + "%");
  ring.className = "ring"; ring.style.setProperty("--p", rate + "%"); state.append(ring, el("p", "● " + tr("الخادم متصل", "Server connected")));
  box.replaceChildren(...tiles, alerts, ...(user.role === "beneficiary" ? [] : [state]), el("small", tr("آخر تحديث: ", "Updated: ") + when(new Date())));
}
// The real 3D map, served by this same site, framed in the middle of the dashboard.
function drawGlobe(box) {
  const frame = el("iframe"); frame.src = "/map?embed=1&lang=" + lang; frame.title = tr("خريطة العمليات", "Operations map");
  const full = el("a", tr("ملء الشاشة", "Full screen")); full.href = "/map"; full.onclick = e => { e.preventDefault(); document.querySelector("nav [data-k=map]").click(); };
  box.replaceChildren(el("h2", frame.title), frame, full);
}
async function drawActivity(feed, chart) {
  const data = await api("activity");
  const list = el("ul"); list.className = "feed";
  for (const e of data.events) {
    const item = el("li"), name = EVENTS[e.action]?.[lang === "ar" ? 0 : 1] || tr("تحديث إداري", "Admin update");
    item.append(el("strong", name + (e.request_id_ref ? " #" + e.request_id_ref : "")), el("small", when(e.at))); list.append(item);
  }
  feed.replaceChildren(el("h2", tr("النشاط الأخير", "Recent activity")), data.events.length ? list : el("p", t("empty")));
  const axis = el("div"); axis.className = "months";
  const max = Math.max(1, ...data.months.map(m => m.n));
  for (const m of data.months) {
    const col = el("div"), bar = el("i"); bar.style.height = Math.round(m.n / max * 100) + "px";
    col.append(el("b", String(m.n)), bar, el("small", m.month)); axis.append(col);
  }
  chart.replaceChildren(el("h2", tr("الإحصاءات الشهرية", "Monthly requests")), axis);
}
const ICONS = {home:"M3 11.5 12 4l9 7.5M5.5 10v8a2 2 0 002 2h9a2 2 0 002-2v-8M10 20v-5h4v5",
  map:"M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
  requests:"M7 3h7l5 5v11a2 2 0 01-2 2H7a2 2 0 01-2-2V5a2 2 0 012-2zM14 3v5h5M9 13h6M9 17h4",
  allocations:"M7 7h11l-3-3M17 17H6l3 3M4 12h.01M20 12h.01",
  stocks:"M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9M8 5.3l8 4.5",
  organizations:"M12 8a3 3 0 100-6 3 3 0 000 6zM5 22a3 3 0 100-6 3 3 0 000 6zM19 22a3 3 0 100-6 3 3 0 000 6zM12 8v4M12 12l-5 5M12 12l5 5",
  manage:"M4 7h9M19 7h1M4 17h1M11 17h9M16 9.5a2.500 2.500 0 100-5 2.500 2.500 0 000 5zM8 19.5a2.500 2.500 0 100-5 2.500 2.500 0 000 5z"};
function icon(name) {
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg"), p = document.createElementNS(ns, "path");
  s.setAttribute("viewBox", "0 0 24 24"); p.setAttribute("d", ICONS[name]); s.append(p); return s;
}
let tab = location.hash.slice(1) || "home";  // lets other pages open a section
setInterval(async () => {
  const box = document.getElementById("summary");
  if (!token || !box || document.hidden) return;
  try {
    const data = await api("summary"), now = JSON.stringify(data);
    const changed = now !== seen; seen = now;
    drawSummary(box, data);
    if (lost) { lost = false; msg.textContent = tr("تمت استعادة الاتصال", "Connection restored"); }
    if (changed) {
      const b = el("button", tr("يوجد تغيير جديد، اضغط للتحديث","New changes, tap to refresh"));
      b.onclick = () => render(); msg.replaceChildren(b);
    }
  } catch (e) { lost = true; msg.textContent = e.message; }
}, 15000);

function keep() {
  for (const f of view.querySelectorAll("form")) {
    if (f === sent) { delete drafts[f.dataset.k]; continue; }
    const values = [...f.elements].filter(i => i.name && i.type !== "password").map(i => [i.name, i.value]);
    drafts[f.dataset.k] = {values, key: f.dataset.key, open: f.closest("details")?.open};
  }
}
function restore() {
  for (const f of view.querySelectorAll("form")) {
    const d = drafts[f.dataset.k];
    if (!d) continue;
    for (const [n, v] of d.values) if (f.elements[n] && v !== "") f.elements[n].value = v;
    f.elements.role?.onchange?.();
    if (d.key) f.dataset.key = d.key;
    const fold = f.closest("details"); if (fold) fold.open = d.open;
  }
}
function signOut() { view.replaceChildren(); drafts = {}; token = user = null; sessionStorage.removeItem("token"); render(); }

async function api(path, body) {
  const headers = {"Content-Type": "application/json"};
  if (token) headers.Authorization = "Token " + token;
  let res;
  try { res = await fetch("/api/v1/" + path, {method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body)}); }
  catch { throw new Error(t("offline")); }
  const data = await res.json().catch(() => null);
  if (res.status === 401) signOut();
  if (!res.ok) {
    const found = [data].flat()[0];
    const known = typeof found === "string" && (AR[found] || lang === "en");
    throw new Error(known ? t(found) : res.status >= 500
      ? tr("تعذر إتمام العملية حالياً. حاول مرة أخرى.","Something went wrong. Please try again.")
      : res.status === 429 ? tr("محاولات كثيرة. انتظر دقيقة ثم حاول.","Too many attempts. Wait a minute.")
      : res.status === 403 ? tr("لا تملك صلاحية لهذه العملية.","You are not allowed to do this.")
      : tr("لم تُقبل العملية. راجع الخانات ثم حاول مرة أخرى.","Not accepted. Check the fields and try again."));
  }
  return data;
}

async function run(button, work) {
  button.disabled = true; msg.textContent = "…";
  const dialog = button.closest("dialog"); dialog?.querySelector(".err")?.remove();
  try { await work(); } catch (e) { msg.textContent = e.message; if (dialog) { const p = el("p", e.message); p.className = "err"; p.setAttribute("role", "alert"); dialog.append(p); } }
  button.disabled = false;
}

function form(action, fields, done) {
  const f = el("form"), box = el("fieldset"), button = el("button", t(action));
  box.append(el("legend", t(action)));
  for (const name of fields) {
    let input = el("input");
    if (name === "category") {
      input = el("select");
      for (const v of categories) { const o = el("option", t(v)); o.value = v; input.append(o); }
    } else if (name === "role" || name === "active") {
      input = el("select");
      for (const v of name === "role" ? ["beneficiary", "reviewer", "org", "admin"] : ["true", "false"]) { const o = el("option", t(v)); o.value = v; input.append(o); }
    } else {
      input.type = name.includes("password") ? "password" : name === "expires" ? "date"
        : ["quantity", "org_id", "user_id", "latitude", "longitude"].includes(name) ? "number" : "text";
      if (["latitude", "longitude"].includes(name)) input.step = "any";
      input.required = !["expires", "org_id"].includes(name) && !(action === "create_user" && name === "region");
    }
    input.name = name;
    const label = el("label", t(name)); label.append(input); box.append(label);
  }
  box.append(button); f.append(box);
  if (action === "create_user") {
    const role = f.elements.role;
    const fit = () => {
      for (const [name, show] of [["org_id", role.value === "org"], ["region", ["reviewer","beneficiary"].includes(role.value)]]) {
        const input = f.elements[name];
        input.disabled = !show; input.required = show; input.parentElement.hidden = !show;
      }
    };
    role.onchange = fit; fit();
  }
  f.dataset.k = action; // the retry key lives on the form, so a receipt is never counted twice
  f.oninput = () => delete f.dataset.key;
  f.onsubmit = event => {
    event.preventDefault();
    if (RISKY.includes(action) && !confirm(tr("هل تريد تنفيذ: ","Confirm: ") + t(action) + "؟")) return;
    const body = Object.fromEntries([...new FormData(f)].filter(([, v]) => v !== ""));
    if (action === "receive_stock") body.key = f.dataset.key ||= Date.now() + "-" + Math.random().toString(36).slice(2);
    run(button, async () => { sent = f; try { await done(body); } finally { sent = null; } });
  };
  return f;
}

function fold(title, content, open = false) {
  const d = el("details"); d.open = open; d.append(el("summary", t(title)), content); return d;
}

async function act(action, body) {
  await api(action, body);
  if (action === "change_password") signOut(); else await render();
  msg.textContent = t("done");
}

// Buttons offered per row. The server enforces permissions and transitions.
function actions(list, row) {
  const r = user.role, s = row.status, a = [];
  const add = (name, body, fields = ["reason"]) => a.push([name, body, fields]);
  if (list === "requests") {
    const id = {rid: row.id};
    if (r === "reviewer") {
      if (s === "submitted") { add("approve", id); add("reject", id); }
      if (s === "approved") { add("reallocate", id); add("close", id); }
    }
    if (["submitted", "approved"].includes(s)) add("cancel", id);
    if (r === "beneficiary" && s === "rejected") add("appeal", id);
  } else if (list === "allocations") {
    const id = {aid: row.id};
    if (r === "org" && s === "reserved") add("dispatch", id, []);
    if (r === "reviewer") {
      if (s === "reserved") add("release", id);
      if (s === "dispatched") { add("confirm", id); add("fail", id); }
      if (s === "failed") add("confirm_return", id);
    }
  } else if (list === "stocks") add("write_off", {stock_id: row.id}, ["quantity", "reason"]);
  else { add("set_verified", {org_id: row.id, verified: !row.verified}); }
  return a;
}

// CSV of every row the server already lets this user see; no other source.
async function exportCsv(list) {
  if (!confirm(tr("قد يحتوي الملف على بيانات شخصية. احفظه في مكان آمن. هل تريد المتابعة؟", "The file may contain personal data. Keep it safe. Continue?"))) return;
  const rows = [];
  let page;
  do { page = await api(list + "?after=" + (rows.at(-1)?.id || 0)); rows.push(...page); } while (page.length === 100);
  if (!rows.length) { msg.textContent = t("empty"); return; }
  // A leading =, +, - or @ would run as a formula in a spreadsheet.
  const cell = v => { let s = String(v ?? ""); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return '"' + s.replaceAll('"', '""') + '"'; };
  const keys = Object.keys(rows[0]);
  const lines = [keys.map(k => cell(t(k)))].concat(rows.map(r => keys.map(k =>
    cell(["status", "category"].includes(k) || typeof r[k] === "boolean" ? t(String(r[k])) : r[k]))));
  const a = el("a");
  a.href = URL.createObjectURL(new Blob(["\ufeff" + lines.map(l => l.join(",")).join("\r\n")], {type: "text/csv;charset=utf-8"}));
  a.download = "ghaith-" + list + ".csv"; a.click(); URL.revokeObjectURL(a.href);
  msg.textContent = t("done");
}

async function show(list, box, after = 0) {
  const rows = await api(list + "?after=" + after);
  if (!rows.length && !after) box.append(el("p", t("empty")));
  for (const row of rows) {
    const card = el("article");
    const dl = el("dl");
    if (row.status) card.dataset.s = row.status;
    for (const [k, v] of Object.entries(row))
      dl.append(el("dt", t(k)), el("dd", ["status", "category"].includes(k) || typeof v === "boolean" ? t(String(v)) : String(v ?? "—")));
    if (list === "stocks") {
      const days = row.expires ? (Date.parse(row.expires) - Date.parse(new Date().toLocaleDateString("en-CA"))) / 864e5 : null;
      const flag = row.available === 0 ? tr("نفد المخزون", "Out of stock") : days !== null && days < 0 ? tr("منتهي الصلاحية", "Expired")
        : days !== null && days <= 30 ? tr("تقترب صلاحيته من الانتهاء", "Expiring soon") : "";
      if (flag) { const s = el("span", flag); s.className = "flag"; card.append(s); }
    }
    card.append(dl);
    for (const [name, body, fields] of actions(list, row))
      { const f = form(name, fields, extra => act(name, {...body, ...extra})); f.dataset.k = name + ":" + row.id; card.append(fold(name, f)); }
    if (list === "requests" && user.role === "reviewer") {
      const b = el("button", t("trace")), out = el("div");
      b.onclick = () => run(b, async () => { out.replaceChildren(timeline(await api(`requests/${row.id}/trace`))); msg.textContent = ""; });
      card.append(b, out);
    }
    box.append(card);
  }
  if (rows.length === 100) {
    const b = el("button", t("more"));
    b.onclick = () => run(b, async () => { await show(list, box, rows.at(-1).id); b.remove(); msg.textContent = ""; });
    box.append(b);
  }
}

async function render() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  const gen = ++renders, stale = () => gen !== renders;
  keep(); view.replaceChildren(); msg.textContent = "";
  if (!token) { view.append(form("login", ["username", "password"], async body => {
    token = (await api("login", body)).token; sessionStorage.setItem("token", token); await render();
  })); return restore(); }
  try {
    user = await api("me");
    categories = await api("categories");
    if (stale()) return;
    const out = el("button", t("logout"));
    out.onclick = () => run(out, async () => { await api("logout", {}); signOut(); });
    const who = el("p"); who.className = "who";
    who.append(el("strong", user.username + " (" + t(user.role) + ")"), out);
    const nav = el("nav"), main = el("main"), pages = {};
    const names = {home: tr("الرئيسية", "Home"), manage: user.role === "admin" ? tr("مركز الإدارة", "Management") : tr("الإجراءات", "Actions")};
    const search = el("input"); search.type = "search";
    search.placeholder = tr("ابحث في العناصر المعروضة: اسم، منطقة، حالة…", "Search shown items: name, region, status…");
    search.setAttribute("aria-label", search.placeholder);
    search.oninput = () => { if (!LISTS[user.role].includes(tab)) go(LISTS[user.role][0]); for (const c of view.querySelectorAll("article")) c.hidden = !c.querySelector("dl").textContent.toLowerCase().includes(search.value.trim().toLowerCase()); };
    const go = key => {
      tab = key; history.replaceState(null, "", "#" + key);
      for (const [k, p] of Object.entries(pages)) p.hidden = k !== key;
      for (const b of nav.children) b.setAttribute("aria-current", b.dataset.k === key ? "page" : "false");
      // The map opens inside this page, so the bottom bar stays. Only one 3D map runs at a time.
      document.body.classList.toggle("on-map", key === "map");
      if (key === "map") {
        geo.replaceChildren();
        if (!pages.map.firstChild) {
          const frame = el("iframe"); frame.src = "/map?lang=" + lang; frame.title = tr("خريطة العمليات", "Operations map"); pages.map.append(frame);
        }
      } else {
        pages.map?.replaceChildren();
        if (key === "home" && seen && !geo.firstChild) drawGlobe(geo);
      }
    };
    main.append(who, search); view.append(nav, main);
    for (const key of ["home", ...LISTS[user.role], "manage"]) {
      const b = el("button"); b.append(icon(key), el("span", names[key] || t(key))); b.dataset.k = key; b.onclick = () => go(key); nav.append(b);
      pages[key] = el("section"); main.append(pages[key]);
    }
    const mapTab = el("button"); mapTab.append(icon("map"), el("span", tr("الخريطة", "Map"))); mapTab.dataset.k = "map"; mapTab.onclick = () => go("map"); nav.insertBefore(mapTab, nav.children[1]);
    pages.map = el("section"); pages.map.className = "mapview"; main.append(pages.map);
    const board = el("div"); board.id = "summary";
    const geo = el("div"); geo.className = "panel geo";
    const cols = el("div"); cols.className = "cols"; cols.append(geo, board);
    if (["admin", "reviewer"].includes(user.role)) {
      const feed = el("div"), chart = el("div"); feed.className = "panel feedbox"; chart.className = "panel chartbox"; cols.append(feed, chart);
      drawActivity(feed, chart).catch(e => feed.replaceChildren(el("p", e.message)));
    }
    pages.home.append(cols);
    const tiles = el("div"); tiles.className = "tiles"; pages.manage.append(el("h2", names.manage), tiles);
    for (const [name, fields] of [...Object.entries(FORMS[user.role]), ["change_password", ["old_password", "new_password"]]]) {
      const b = el("button", t(name)), d = el("dialog"), close = el("button", tr("إغلاق النافذة", "Close window"));
      b.className = "tile"; b.onclick = () => d.showModal(); close.onclick = () => d.close();
      d.append(el("h2", t(name)), form(name, fields, body => act(name, body)), close);
      tiles.append(b); pages.manage.append(d);
    }
    go(pages[tab] ? tab : "home");
    const counts = await api("summary"); if (stale()) return; seen = JSON.stringify(counts); drawSummary(board, counts);
    if (tab !== "map") drawGlobe(geo);
    for (const list of LISTS[user.role]) {
      if (stale()) return;
      const box = el("div"); box.className = "list"; box.append(el("h2", t(list))); pages[list].append(box);
      const csv = el("button", tr("تنزيل تقرير CSV: ", "Download CSV report: ") + t(list)); csv.onclick = () => run(csv, () => exportCsv(list)); box.append(csv);
      await show(list, box);
    }
    if (!stale()) restore();
  } catch (e) { if (!stale()) msg.textContent = e.message; }
}
document.getElementById("lang").onclick = () => { lang = lang === "ar" ? "en" : "ar"; localStorage.setItem("lang", lang); render(); };
render();
