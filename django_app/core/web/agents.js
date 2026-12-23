const view = document.getElementById("view"), msg = document.getElementById("msg");
const token = sessionStorage.getItem("token");
const STATE = {enabled: "مفعّل (يعمل عند الطلب)", disabled: "متوقف", isolated: "معزول"};
const ROLE = {admin: "مدير", reviewer: "مراجع", org: "منظمة", beneficiary: "مستفيد"};
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
const when = iso => new Date(iso).toLocaleString(document.documentElement.lang === "en" ? "en-GB" : "ar-MA");

async function api(path, body) {
  const res = await fetch("/api/v1/" + path, {method: body ? "POST" : "GET",
    headers: {Authorization: "Token " + token, "Content-Type": "application/json"}, body: body && JSON.stringify(body)});
  if (!res.ok) throw new Error(res.status === 401 ? "انتهت الجلسة، سجّل الدخول من الصفحة الرئيسية." :
    res.status === 403 ? "لا تملك هذه الصلاحية." : "تعذر تنفيذ الإجراء في الحالة الحالية.");
  return res.json();
}
function button(label, work) {
  const b = el("button", label);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true; msg.textContent = "";
    try { await work(); } catch (e) { msg.textContent = e.message; }
    b.disabled = false;
  };
  return b;
}
// Which section of the main page shows the item a finding talks about, per role.
const TARGET = {request: {reviewer: "requests", beneficiary: "requests"}, allocation: {reviewer: "allocations", org: "allocations"},
  stock: {org: "stocks"}, region: {admin: "map", reviewer: "map"}};
const TOOL = {guide: "الإرشاد", my_requests: "طلباتي", review_queue: "مراجعة الطلبات", stock_check: "فحص المخزون",
  delivery_watch: "متابعة التسليم", report: "التقارير", data_quality: "جودة البيانات", region_balance: "توازن المناطق"};
const RANK = {bad: 0, warn: 1, info: 2};
let role = "";
function results(list) {
  const box = el("div"); box.append(el("h2", "نتيجة التشغيل"));
  for (const r of list) {
    const card = el("article"); card.append(el("strong", r.agent));
    if (!r.ok) card.append(el("p", "فشل التشغيل وسُجّل في السجل.", "bad"));
    else if (!r.findings.length) card.append(el("p", "لا ملاحظات."));
    const count = level => r.findings.filter(f => f.level === level).length;
    if (r.findings.length) card.append(el("p", "عاجل: " + count("bad") + " · تنبيه: " + count("warn") + " · معلومة: " + count("info")));
    for (const f of [...r.findings].sort((a, b) => RANK[a.level] - RANK[b.level])) {
      const line = el("p", f.text, f.level), kind = Object.keys(TARGET).find(k => k in f), tab = kind && TARGET[kind][role];
      if (tab) { const link = el("a", " فتح ←"); link.href = "/#" + tab; line.append(link); }
      card.append(line);
    }
    box.append(card);
  }
  return box;
}
function change(path, ask, extra) {
  const reason = prompt(ask);
  return reason ? api(path, {...extra, reason}).then(() => load()) : Promise.resolve();
}
async function load(output) {
  const d = await api("agents");
  role = d.role;
  view.replaceChildren(button("تشغيل كل الوكلاء المسموحين", async () => load(await api("agents/run_all", {}))));
  if (output) view.append(results(output));
  if (d.role === "reviewer") {
    view.append(el("h2", "بانتظار موافقتك"));
    if (!d.proposals.length) view.append(el("p", "لا توجد اقتراحات."));
    for (const p of d.proposals) {
      const card = el("article");
      card.append(el("strong", (p.action === "approve" ? "الموافقة على الطلب " : "تحرير التخصيص ") + p.target),
        el("p", p["agent__name"] + ": " + p.reason),
        button("أوافق", () => change("agents/decide", "سبب الموافقة", {proposal_id: p.id, accept: true})),
        button("تجاهل", () => change("agents/decide", "سبب التجاهل", {proposal_id: p.id, accept: false})));
      view.append(card);
    }
  }
  view.append(el("h2", "سجل الوكلاء"));
  const grid = el("div", undefined, "grid");
  for (const a of d.agents) {
    const card = el("article");
    card.append(el("h2", a.name), el("p", a.purpose), el("p", "الحالة: " + STATE[a.state]),
      el("p", "الأدوات: " + a.tools.map(t => TOOL[t] || t).join("، ")), el("p", "الأدوار المسموحة: " + a.roles.map(r => ROLE[r]).join("، ")),
      el("p", "آخر نشاط: " + (a.last ? when(a.last.at) + (a.last.ok ? " (نجح، " + a.last.findings + " ملاحظة)" : " (فشل)") : "لم يعمل بعد")));
    if (a.can_run) card.append(button("تشغيل", async () => load([await api("agents/run", {agent_id: a.id})])));
    if (d.role === "admin") for (const [state, label] of [["enabled", "تفعيل"], ["disabled", "إيقاف"], ["isolated", "عزل"]])
      if (a.state !== state) card.append(button(label, () => change("agents/state", "سبب: " + label, {agent_id: a.id, state})));
    grid.append(card);
  }
  view.append(grid);
  if (d.role === "admin") {
    const form = el("form"); form.append(el("h2", "بناء وكيل جديد"));
    const field = label => { const l = el("label", label), i = el("input"); i.required = true; l.append(i); form.append(l); return i; };
    const name = field("الاسم"), purpose = field("المهمة");
    const set = el("fieldset"); set.append(el("legend", "الأدوات"));
    for (const t of d.tools) {
      const l = el("label", undefined, "pick"), c = el("input"); c.type = "checkbox"; c.value = t;
      l.append(c, el("span", TOOL[t] || t)); set.append(l);
    }
    form.append(set);
    form.append(el("button", "إنشاء"));
    form.onsubmit = async e => {
      e.preventDefault();
      const tools = [...set.querySelectorAll("input:checked")].map(c => c.value).join(",");
      if (!tools) { msg.textContent = "اختر أداة واحدة على الأقل."; msg.scrollIntoView({block: "center"}); return; }
      try { await api("agents/create", {name: name.value, purpose: purpose.value, tools}); await load(); }
      catch (err) { msg.textContent = err.message; }
    };
    view.append(form);
  }
  view.append(el("h2", "آخر العمليات"));
  for (const l of d.logs) view.append(el("p", when(l.at) + " · " + l["agent__name"] + " · " + ROLE[l["actor__role"]] + " · " + (l.ok ? "نجح" : "فشل")));
}
if (token) load().catch(e => { msg.textContent = e.message; });
else msg.textContent = "سجّل الدخول من الصفحة الرئيسية أولاً.";
