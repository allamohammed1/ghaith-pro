/* One language per screen. Arabic is the source text; this file supplies the English.
   It follows <html lang>, which app.js sets on the main page. */
(() => {
  const html = document.documentElement, standalone = !document.querySelector("header #lang");
  const read = () => { try { return localStorage.getItem("lang") === "en" ? "en" : "ar"; } catch { return "ar"; } };
  const save = v => { try { localStorage.setItem("lang", v); } catch { /* private mode */ } };
  html.lang = read(); html.dir = html.lang === "en" ? "ltr" : "rtl";

  const EN = new Map(Object.entries({
    "English":"العربية", "منصة واحدة. نواة واحدة. عمليات حقيقية.":"One platform. One core. Real operations.",
    "ساعد محتاجاً":"Help someone", "الوكلاء":"Agents", "خريطة العالم":"World map", "تكبير الخط":"Larger text", "التنبيهات":"Alerts",
    "مركز الوكلاء":"Agent Center", "مركز الوكلاء ←":"Agent Center →", "ساعد محتاجاً · GHAITH":"Help someone · GHAITH",
    "مساعد العمليات (قواعد ثابتة)":"Operations assistant (fixed rules)", "افحص الآن":"Check now", "جارٍ الفحص…":"Checking…",
    "تعذر الفحص. حاول مرة أخرى.":"Check failed. Try again.",
    "الرئيسية":"Home", "→ الرئيسية":"← Home", "الخريطة":"Map", "الإدارة":"Management",
    "وكلاء يعملون":"Agents that work by", "بقواعد ثابتة":"fixed rules",
    ". لا يوجد نموذج لغوي متصل، ولا تُرسل أي بيانات لخدمة خارجية.":". No language model is connected and no data is sent to an external service.",
    "مفعّل (يعمل عند الطلب)":"Enabled (runs on demand)", "متوقف":"Stopped", "معزول":"Isolated",
    "مدير":"Admin", "مراجع":"Reviewer", "منظمة":"Organization", "مستفيد":"Beneficiary",
    "الإرشاد":"Guide", "طلباتي":"My requests", "مراجعة الطلبات":"Request review", "فحص المخزون":"Stock check",
    "متابعة التسليم":"Delivery follow-up", "التقارير":"Reports", "جودة البيانات":"Data quality", "توازن المناطق":"Region balance",
    "خدمة المستفيدين":"Beneficiary service", "تحليل الطلبات":"Request analysis", "المخزون":"Stock", "التسليمات":"Deliveries", "تحليل المناطق":"Region analysis",
    "يشرح للمستفيد حالة طلباته والخطوة التالية.":"Explains request status and the next step to the beneficiary.",
    "يشرح خطوات استخدام المنصة حسب الدور.":"Explains how to use the platform for each role.",
    "يكشف النواقص ويقارن الطلبات بالمخزون ويقترح دون أن يقرر.":"Finds gaps, compares requests with stock and suggests without deciding.",
    "ينبه على المخزون المنتهي أو القريب من الانتهاء.":"Warns about expired or soon-to-expire stock.",
    "يتابع المُرسل والمتعذر والمحجوز من مخزون منتهي.":"Follows dispatched, failed and expired reserved goods.",
    "يلخص أعداد الطلبات والتخصيصات حسب الحالة.":"Summarizes requests and allocations by status.",
    "يكشف البيانات الناقصة والمناطق غير الظاهرة على الخريطة.":"Finds missing data and regions not shown on the map.",
    "يقارن الطلب بالمخزون في كل منطقة ويقترح التنسيق دون نقل أي شيء.":"Compares demand and stock per region and suggests coordination without moving anything.",
    "تشغيل كل الوكلاء المسموحين":"Run all permitted agents", "نتيجة التشغيل":"Run results",
    "فشل التشغيل وسُجّل في السجل.":"The run failed and was logged.", "لا ملاحظات.":"No findings.", "فتح ←":"Open →",
    "بانتظار موافقتك":"Waiting for your approval", "لا توجد اقتراحات.":"No suggestions.", "أوافق":"Approve", "تجاهل":"Dismiss",
    "سبب الموافقة":"Reason for approval", "سبب التجاهل":"Reason for dismissal", "سجل الوكلاء":"Agent registry",
    "تشغيل":"Run", "تفعيل":"Enable", "إيقاف":"Stop", "عزل":"Isolate",
    "سبب: تفعيل":"Reason: enable", "سبب: إيقاف":"Reason: stop", "سبب: عزل":"Reason: isolate",
    "بناء وكيل جديد":"Build a new agent", "الاسم":"Name", "المهمة":"Task", "الأدوات":"Tools", "إنشاء":"Create",
    "اختر أداة واحدة على الأقل.":"Choose at least one tool.", "آخر العمليات":"Recent runs",
    "سجّل الدخول من الصفحة الرئيسية أولاً.":"Sign in on the home page first.",
    "انتهت الجلسة، سجّل الدخول من الصفحة الرئيسية.":"Session ended. Sign in on the home page.",
    "لا تملك هذه الصلاحية.":"You do not have this permission.", "تعذر تنفيذ الإجراء في الحالة الحالية.":"This action is not possible in the current state.",
    "نعرض الاحتياج حسب المنطقة فقط، حمايةً لأصحابه. أرسل عرضك، ويتولى مراجع المنطقة التواصل معك.":"Needs are shown by region only, to protect people. Send your offer and the region’s reviewer will contact you.",
    "لا ترسل مالاً لمن يدّعي أنه منا قبل التحقق.":"Do not send money to anyone claiming to be us before you verify them.",
    "يُحفظ اسمك ووسيلة تواصلك ليطّلع عليهما مراجع المنطقة ومدير المنصة.":"Your name and contact are saved for the region’s reviewer and the platform admin.",
    "غذاء":"Food", "ملابس":"Clothing", "مستلزمات طبية":"Medical supplies", "مأوى":"Shelter", "نظافة":"Hygiene", "تعليم":"Education", "أخرى":"Other",
    "اسمك":"Your name", "هاتفك أو بريدك":"Your phone or email", "ماذا تستطيع أن تقدم؟":"What can you offer?",
    "أرسل عرض المساعدة":"Send help offer", "وصل عرضك، جزاك الله خيراً.":"Your offer was received. Thank you.",
    "أرسلت عروضاً كثيرة، حاول لاحقاً.":"Too many offers. Try again later.", "تعذر الإرسال.":"Could not send.",
    "لا توجد احتياجات مفتوحة الآن.":"There are no open needs right now.", "أريد المساعدة":"I want to help",
    "المنطقة على الخريطة":"Region on the map", "العروض الواردة":"Offers received", "لم يصل أي عرض بعد.":"No offers yet.", "تعذر الاتصال.":"Connection failed.",
    "من صفحة «طلب مساعدة» اختر الصنف والكمية.":"On the “Ask for help” page, choose the item and quantity.",
    "اكتب وصف الحاجة ووسيلة تواصل.":"Describe your need and add a contact.",
    "تابع حالة طلبك في «الطلبات». يمكنك الاعتراض مرة واحدة إذا رُفض.":"Follow your request under “Requests”. You can appeal once if it is rejected.",
    "راجع الطلبات قيد المراجعة في منطقتك.":"Review the pending requests in your region.",
    "الموافقة تحجز من مخزون منظمة موثقة.":"Approval reserves stock from a verified organization.",
    "أكّد التسليم أو سجّل تعذره.":"Confirm the delivery or record a failure.", "سجّل استلام المخزون.":"Record received stock.",
    "أرسل التخصيصات المحجوزة.":"Dispatch reserved allocations.", "اشطب التالف مع ذكر السبب.":"Write off damaged goods and give the reason.",
    "سجّل المنظمات ووثّقها.":"Register and verify organizations.", "أنشئ المستخدمين.":"Create users.", "حدّد مراكز المناطق للخريطة.":"Set region centres for the map."
  }));
  const word = v => EN.get(v) || v;
  const STATUS = {submitted:"awaiting a reviewer’s decision.", approved:"approved, awaiting dispatch or delivery confirmation.",
    rejected:"rejected. You can appeal once.", cancelled:"cancelled.", closed:"closed."};
  const AR_STATUS = {"ينتظر قرار المراجع.":"submitted", "مقبول، وينتظر الإرسال أو تأكيد التسليم.":"approved",
    "مرفوض. يمكنك الاعتراض مرة واحدة.":"rejected", "ملغى.":"cancelled", "مغلق.":"closed"};
  const RULES = [
    [/^الوكلاء الذين عملوا: (\d+)(?:، وفشل منهم: (\d+))? · ملاحظات تحتاج انتباهك: (\d+)$/, (a, f, n) => `Agents run: ${a}${f ? ", failed: " + f : ""} · Items needing attention: ${n}`],
    [/^عاجل: (\d+) · تنبيه: (\d+) · معلومة: (\d+)$/, (a, b, c) => `Urgent: ${a} · Warnings: ${b} · Info: ${c}`],
    [/^الحالة: (.+)$/, s => "State: " + word(s)],
    [/^(الأدوات|الأدوار المسموحة): (.+)$/, (k, l) => (k === "الأدوات" ? "Tools: " : "Allowed roles: ") + l.split("، ").map(word).join(", ")],
    [/^آخر نشاط: لم يعمل بعد$/, () => "Last activity: never run"],
    [/^آخر نشاط: (.+) \(نجح، (\d+) ملاحظة\)$/, (d, n) => `Last activity: ${d} (succeeded, ${n} findings)`],
    [/^آخر نشاط: (.+) \(فشل\)$/, d => `Last activity: ${d} (failed)`],
    [/^(.+) · (.+) · (مدير|مراجع|منظمة|مستفيد) · (نجح|فشل)$/, (d, a, r, ok) => `${d} · ${word(a)} · ${word(r)} · ${ok === "نجح" ? "succeeded" : "failed"}`],
    [/^الموافقة على الطلب (\d+)$/, i => "Approve request " + i], [/^تحرير التخصيص (\d+)$/, i => "Release allocation " + i],
    [/^طلبات: (\d+)، الكمية المطلوبة: (\d+)$/, (a, b) => `Requests: ${a}, units needed: ${b}`],
    [/^الطلب (\d+): ينقصه (.+)\.$/, (i, m) => `Request ${i}: missing ${m.replace("وصف الحاجة", "description").replace("وسيلة التواصل", "contact").replace(" و", " and ")}.`],
    [/^الطلب (\d+) \(منذ (\d+) يوم\): المخزون (\d+) والمطلوب (\d+)\.$/, (i, d, h, n) => `Request ${i} (${d} days): stock ${h}, needed ${n}.`],
    [/^الطلب (\d+) \(منذ (\d+) يوم\): المخزون يكفيه\.$/, (i, d) => `Request ${i} (${d} days): enough stock.`],
    [/^الطلب (\d+): بلا وسيلة تواصل\.$/, i => `Request ${i}: no contact.`],
    [/^الطلب (\d+): (.+)$/, (i, s) => `Request ${i}: ${STATUS[AR_STATUS[s]] || s}`],
    [/^(?:.+: )?قاعدة: البيانات مكتملة والمخزون يكفي\. القرار لك\. الانتظار (\d+) يوم\.$/, d => `Rule: data is complete and stock is enough. You decide. Waiting ${d} days.`],
    [/^(?:.+: )?قاعدة: لا يمكن إرسال مخزون منتهي الصلاحية\.$/, () => "Rule: expired stock cannot be dispatched."],
    [/^المخزون (\d+): (\d+) وحدة منتهية الصلاحية، راجع شطبها\.$/, (i, n) => `Stock ${i}: ${n} expired units, review for write-off.`],
    [/^المخزون (\d+): (\d+) وحدة تنتهي في (.+)\.$/, (i, n, d) => `Stock ${i}: ${n} units expire on ${d}.`],
    [/^التخصيص (\d+): تعذر التسليم وينتظر تأكيد الإرجاع\.$/, i => `Allocation ${i}: delivery failed, return not yet confirmed.`],
    [/^التخصيص (\d+): مُرسل وينتظر تأكيد التسليم\.$/, i => `Allocation ${i}: dispatched, delivery not yet confirmed.`],
    [/^التخصيص (\d+): محجوز من مخزون منتهي\.$/, i => `Allocation ${i}: reserved from expired stock.`],
    [/^(الطلبات|التخصيصات) - (\w+): (\d+)$/, (k, s, n) => `${k === "الطلبات" ? "Requests" : "Allocations"} - ${s}: ${n}`],
    [/^المنطقة «(.+)»: بلا إحداثيات، فلن تظهر على الخريطة\.$/, r => `Region “${r}”: no coordinates, so it is not shown on the map.`],
    [/^المنظمة (\d+): غير موثقة ولديها مخزون لا يمكن تخصيصه\.$/, i => `Organization ${i}: unverified, its stock cannot be allocated.`],
    [/^(.+?)( \(بلا موقع على الخريطة\))? - (\w+): (فائض|نقص) (\d+) وحدة\.$/, (r, w, c, k, n) => `${r}${w ? " (not on the map)" : ""} - ${c}: ${k === "فائض" ? "surplus" : "shortage"} of ${n} units.`],
    [/^للتنسيق: (\w+) متوفر بفائض في (.+) وناقص في (.+)\. النقل قرار بشري\.$/, (c, d, r) => `To coordinate: ${c} has a surplus in ${d.replaceAll("، ", ", ")} and a shortage in ${r}. Moving it is a human decision.`]
  ];
  function toEnglish(value) {
    const key = value.trim();
    if (!key) return value;
    let out = EN.get(key);
    if (out === undefined) for (const [re, make] of RULES) { const m = key.match(re); if (m) { out = make(...m.slice(1)); break; } }
    return out === undefined ? value : value.replace(key, () => out);
  }

  // Remember the Arabic original so switching back restores it.
  const seen = new WeakMap();
  function swap(node, slot, get, set) {
    let memo = seen.get(node);
    if (!memo) seen.set(node, memo = {});
    const now = get();
    if (!memo[slot] || (now !== memo[slot].ar && now !== memo[slot].en)) memo[slot] = {ar: now, en: toEnglish(now)};
    const want = html.lang === "en" ? memo[slot].en : memo[slot].ar;
    if (now !== want) set(want);
  }
  function apply() {
    const walker = document.createTreeWalker(html, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode())
      if (!/^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.nodeName)) swap(n, "text", () => n.data, v => { n.data = v; });
    for (const e of document.querySelectorAll("[aria-label]"))
      swap(e, "aria", () => e.getAttribute("aria-label"), v => e.setAttribute("aria-label", v));
  }
  const ask = window.prompt.bind(window);
  window.prompt = text => ask(html.lang === "en" ? toEnglish(text) : text);

  new MutationObserver(apply).observe(html, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["lang", "aria-label"]});
  document.addEventListener("DOMContentLoaded", () => {
    if (standalone) {
      const b = document.createElement("button"); b.type = "button"; b.textContent = "English";
      b.style.cssText = "width:auto;min-height:46px;margin-inline-start:1rem";
      b.onclick = () => { save(html.lang === "en" ? "ar" : "en"); location.reload(); };
      document.querySelector("main").prepend(b);
    }
    apply();
  });
})();
