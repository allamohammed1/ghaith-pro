const NAMES = {food: "غذاء", clothing: "ملابس", medical: "مستلزمات طبية", shelter: "مأوى", hygiene: "نظافة", education: "تعليم", other: "أخرى"};
const msg = document.getElementById("msg"), box = document.getElementById("needs");
const el = (tag, text) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; return e; };

function offerForm(need) {
  const form = el("form");
  const field = (label, max, required) => {
    const l = el("label", label), i = el("input"); i.maxLength = max; i.required = required; l.append(i); form.append(l); return i;
  };
  const name = field("اسمك", 80, true), contact = field("هاتفك أو بريدك", 120, true), message = field("ماذا تستطيع أن تقدم؟", 300, false);
  const send = el("button", "أرسل عرض المساعدة");
  form.append(send);
  form.onsubmit = async e => {
    e.preventDefault();
    send.disabled = true;  // one offer per tap
    let res;
    try {
      res = await fetch("/api/v1/public/offer", {method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({region: need.region, category: need.category, name: name.value, contact: contact.value, message: message.value})});
    } catch {
      msg.textContent = "تعذر الاتصال.";
      send.disabled = false;
      msg.scrollIntoView({block: "center"});
      return;
    }
    msg.textContent = res.ok ? "وصل عرضك، جزاك الله خيراً." : res.status === 429 ? "أرسلت عروضاً كثيرة، حاول لاحقاً." : "تعذر الإرسال.";
    send.disabled = false;
    if (res.ok) form.remove();
    msg.scrollIntoView({block: "center"});
  };
  return form;
}

async function load() {
  const reply = await fetch("/api/v1/public/needs");
  if (!reply.ok) throw new Error(reply.status);
  const needs = await reply.json();
  if (!needs.length) box.append(el("p", "لا توجد احتياجات مفتوحة الآن."));
  for (const n of needs) {
    const card = el("article"), help = el("button", "أريد المساعدة");
    card.append(el("h2", n.region + " · " + (NAMES[n.category] || n.category)), el("p", "طلبات: " + n.requests + "، الكمية المطلوبة: " + n.units));
    if (n.centre) {
      const a = el("a", "المنطقة على الخريطة"); a.href = `https://www.openstreetmap.org/#map=9/${n.centre[0]}/${n.centre[1]}`; a.rel = "noopener noreferrer"; a.target = "_blank"; card.append(a);
    }
    help.type = "button"; help.onclick = () => { help.replaceWith(offerForm(n)); };
    card.append(help); box.append(card);
  }
  const token = sessionStorage.getItem("token");  // reviewers and the admin also see the offers received
  if (!token) return;
  const res = await fetch("/api/v1/offers", {headers: {Authorization: "Token " + token}});
  if (!res.ok) return;
  const list = document.getElementById("offers");
  list.append(el("h2", "العروض الواردة"));
  const offers = await res.json();
  if (!offers.length) list.append(el("p", "لم يصل أي عرض بعد."));
  for (const o of offers) {
    const card = el("article");
    card.append(el("strong", o.name + " — " + o.contact), el("p", o.region + " · " + (NAMES[o.category] || o.category)), el("p", o.message));
    list.append(card);
  }
}
load().catch(() => { msg.textContent = "تعذر الاتصال."; });
