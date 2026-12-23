// GHAITH Smart Guide: pictures, voice and one question per screen.
// Rules: never guesses or fills personal data, never decides eligibility, sends only after "Yes".
// Nothing goes to an outside AI service; reading aloud uses the device's own voice.
const PICS = {food:"🍞", clothing:"👕", medical:"💊", shelter:"🏠", hygiene:"🧼", education:"📚", other:"📦"};
const HINTS = {
  username:["اسم الدخول الذي أعطاك إياه المسؤول.","The sign-in name the administrator gave you."],
  password:["كلمة سرية. لا تعطها لأحد.","A secret word. Do not share it."],
  old_password:["كلمة المرور التي تستعملها الآن.","The password you use now."],
  new_password:["اختر كلمة طويلة يصعب تخمينها.","Choose a long password that is hard to guess."],
  name:["الاسم الرسمي كما هو مكتوب.","The official name, as written."],
  region:["اسم المنطقة، بنفس الكتابة في كل مرة.","Area name, spelled the same way every time."],
  role:["نوع المستخدم: مستفيد، مراجع، منظمة، مدير.","Type of user: beneficiary, reviewer, organization, admin."],
  org_id:["رقم المنظمة، تجده في صفحة المنظمات.","Organization number, shown on the Organizations page."],
  user_id:["رقم المستخدم. تأكد منه قبل الإرسال.","User number. Check it before sending."],
  latitude:["خط العرض، مثال: 33.5731","Latitude, for example 33.5731"],
  longitude:["خط الطول، مثال: -7.5898","Longitude, for example -7.5898"],
  quantity:["عدد صحيح، 1 أو أكثر.","A whole number, 1 or more."],
  reason:["اكتب سبب قرارك بوضوح. يحفظ في السجل.","State your reason clearly. It is saved in the log."],
  active:["نعم: الحساب يعمل. لا: الحساب متوقف.","Yes: account works. No: account stopped."],
  category:["نوع المساعدة.","Kind of aid."],
  expires:["تاريخ انتهاء الصلاحية، إن وجد.","Expiry date, if there is one."],
  description:["اشرح ما تحتاج إليه بكلمات بسيطة.","Say what you need in simple words."],
  contact:["رقم هاتفك أو هاتف شخص تثق به.","Your phone, or the phone of someone you trust."]};
const say = (ar, en) => lang === "ar" ? ar : en;

function speak(text) {
  if (!("speechSynthesis" in window)) return alert(say("هذا الهاتف لا يدعم القراءة بالصوت.", "This phone cannot read aloud."));
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); u.lang = lang === "ar" ? "ar" : "en"; u.rate = .85;
  speechSynthesis.speak(u);
}

function openGuide() {
  const KEY = "guide-draft:" + user.username;
  let d = {step:0, category:"", quantity:1, description:"", contact:""}, voice = false;
  try { Object.assign(d, JSON.parse(sessionStorage.getItem(KEY))); } catch {}
  const box = el("dialog"); box.className = "guide"; document.body.append(box);
  const save = () => sessionStorage.setItem(KEY, JSON.stringify(d));
  const close = () => { window.speechSynthesis?.cancel(); box.close(); box.remove(); };
  box.oncancel = close;
  const button = (text, run, cls) => { const b = el("button", text); b.type = "button"; b.onclick = run; if (cls) b.className = cls; return b; };
  const go = n => { d.step = n; save(); draw(); };

  function draw(error = "") {
    const steps = [
      {pic:"🤝", title:say("مرحباً بك", "Welcome"), text:say("سأساعدك على طلب المساعدة. سؤال واحد في كل مرة. لن يرسل شيء قبل موافقتك. اضغط زر الصوت لأقرأ لك.", "I will help you ask for aid. One question at a time. Nothing is sent until you agree. Press the sound button and I will read to you.")},
      {pic:"❓", title:say("ماذا تحتاج؟", "What do you need?"), text:say("اضغط على الصورة التي تشبه حاجتك. خبز للغذاء، قميص للملابس، دواء للمستلزمات الطبية، بيت للمأوى.", "Press the picture that matches your need. Bread is food, shirt is clothing, pill is medical supplies, house is shelter.")},
      {pic:PICS[d.category] || "🔢", title:say("كم العدد؟", "How many?"), text:say("اضغط زائد لتزيد العدد، وناقص لتنقصه.", "Press plus to add, minus to take away.")},
      {pic:"💬", title:say("اشرح حاجتك (اختياري)", "Explain your need (optional)"), text:say("إذا كنت لا تعرف الكتابة فاضغط التالي، أو اطلب من شخص تثق به أن يكتب كلامك كما تقوله.", "If you cannot write, press Next, or ask someone you trust to write your own words.")},
      {pic:"📞", title:say("كيف نتصل بك؟ (اختياري)", "How can we reach you? (optional)"), text:say("اكتب رقم هاتفك، أو رقم جار تثق به بعد موافقته. لا تكتب أي كلمة سر هنا.", "Type your phone number, or a trusted neighbour's with their permission. Never type a password here.")},
      {pic:"✅", title:say("راجع ثم أرسل", "Check, then send"), text:""},
      {pic:"📨", title:say("وصل طلبك", "Your request was received"), text:say("سيقرأ موظف طلبك ويقرر. إرسال الطلب لا يعني أنه قُبل. ارجع إلى صفحة الطلبات لتعرف حالته.", "A staff member will read it and decide. Sending does not mean it is accepted. Check the Requests page for its status.")}];
    const s = steps[d.step];
    if (d.step === 5) s.text = say(`طلبك: ${t(d.category)}. العدد: ${d.quantity}. الشرح: ${d.description || "لا يوجد"}. الهاتف: ${d.contact || "لا يوجد"}. إذا كان صحيحاً فاضغط: نعم، أرسل.`, `Your request: ${t(d.category)}. Number: ${d.quantity}. Details: ${d.description || "none"}. Phone: ${d.contact || "none"}. If this is right, press Yes, send.`);
    const bar = el("div"); bar.className = "dots";
    for (let i = 1; i <= 5; i++) { const dot = el("i"); if (i <= d.step) dot.className = "on"; bar.append(dot); }
    const pic = el("div", s.pic); pic.className = "pic"; pic.setAttribute("aria-hidden", "true");
    const alertLine = el("p", error); alertLine.className = "err"; alertLine.setAttribute("role", "alert");
    const read = () => { voice = true; speak(s.title + ". " + s.text); };
    box.replaceChildren(button("✕ " + say("إغلاق", "Close"), close), bar, pic, el("h2", s.title), el("p", s.text), button("🔊 " + say("اقرأ لي", "Read to me"), read), alertLine);
    if (d.step === 1) {
      const grid = el("div"); grid.className = "pics";
      for (const c of categories) {
        const b = button("", () => { d.category = c; go(2); }, d.category === c ? "on" : "");
        b.append(el("span", PICS[c] || "📦"), el("b", t(c))); grid.append(b);
      }
      box.append(grid);
    }
    if (d.step === 2) {
      const row = el("div"), num = el("output", String(d.quantity)); row.className = "count";
      const add = n => () => { d.quantity = Math.min(1000000, Math.max(1, d.quantity + n)); num.textContent = d.quantity; save(); if (voice) speak(String(d.quantity)); };
      row.append(button("−", add(-1)), num, button("+", add(1))); box.append(row);
    }
    if (d.step === 3 || d.step === 4) {
      const key = d.step === 3 ? "description" : "contact", field = el(d.step === 3 ? "textarea" : "input");
      field.maxLength = d.step === 3 ? 500 : 120; if (d.step === 4) field.inputMode = "tel";
      field.value = d[key]; field.setAttribute("aria-label", s.title);
      field.oninput = () => { d[key] = field.value; save(); }; box.append(field);
    }
    const nav = el("div"); nav.className = "steps";
    if (d.step > 0 && d.step < 6) nav.append(button(say("→ السابق", "← Back"), () => go(d.step - 1)));
    if ([0, 2, 3, 4].includes(d.step)) nav.append(button(say("التالي ←", "Next →"), () => go(d.step + 1), "main"));
    if (d.step === 5) {
      const send = button(say("نعم، أرسل", "Yes, send"), async () => {
        send.disabled = true;
        const body = {category:d.category, quantity:d.quantity};
        for (const k of ["description", "contact"]) if (d[k].trim()) body[k] = d[k].trim();
        try { await api("submit", body); sessionStorage.removeItem(KEY); d.step = 6; draw(); }
        catch (e) { draw(e.message + " " + say("معلوماتك ما زالت محفوظة.", "Your answers are still saved.")); }
      }, "main");
      nav.append(send);
    }
    if (d.step === 6) nav.append(button(say("تم", "Done"), () => { close(); render(); }, "main"));
    box.append(nav);
    if (voice) speak(error || s.title + ". " + s.text);
  }
  if (d.step > 1 && !categories.includes(d.category)) d.step = 1;
  draw(); box.showModal();
}

// Adds the big guide button for beneficiaries and a plain hint under every form field for everyone.
function decorate() {
  for (const input of view.querySelectorAll("label > [name]")) {
    const hint = HINTS[input.name];
    if (hint && !input.parentElement.querySelector(".hint")) { const s = el("small", say(...hint)); s.className = "hint"; input.parentElement.append(s); }
  }
  // A "listen" button on every form (sign-in included), for people who cannot read. Never reads typed values.
  for (const f of view.querySelectorAll("form")) {
    if (f.querySelector(".listen")) continue;
    const b = el("button", "🔊 " + say("اسمع الشرح", "Listen to help")); b.type = "button"; b.className = "listen";
    b.onclick = () => {
      const title = f.closest("dialog")?.querySelector("h2")?.textContent || say("تسجيل الدخول", "Sign in");
      const fields = [...f.querySelectorAll("label > [name]")].map((i, n) =>
        say("الخانة ", "Field ") + (n + 1) + ": " + i.parentElement.firstChild.textContent + ". " + (HINTS[i.name] ? say(...HINTS[i.name]) : ""));
      speak([title, ...fields, say("لن يرسل شيء حتى تضغط زر الإرسال الذهبي.", "Nothing is sent until you press the gold button.")].join(". "));
    };
    f.prepend(b);
  }
  const main = view.querySelector("main");
  if (user?.role === "beneficiary" && main && !main.querySelector(".guide-open")) {
    const b = el("button", "🤝 " + say("ساعدني على طلب المساعدة", "Help me ask for aid")); b.className = "guide-open"; b.onclick = openGuide;
    main.firstElementChild.after(b);
  }
}
// Stop reading when a window is closed.
view.addEventListener("close", () => window.speechSynthesis?.cancel(), true);
new MutationObserver(decorate).observe(view, {childList:true, subtree:true});
decorate();
document.getElementById("zoom").onclick = () => { const big = document.documentElement.classList.toggle("big"); localStorage.setItem("big-text", big ? "1" : ""); };
if (localStorage.getItem("big-text")) document.documentElement.classList.add("big");

// Explains a wrong value under its field while the person types. The server still checks everything.
function problem(input) {
  const v = input.value.trim(), n = Number(v);
  if (!v) return input.required ? say("هذه الخانة مطلوبة. اكتب فيها.", "This field is required.") : "";
  if (input.name === "quantity" && !(Number.isInteger(n) && n >= 1)) return say("اكتب عدداً صحيحاً، 1 أو أكثر.", "Enter a whole number, 1 or more.");
  if (input.name === "latitude" && !(Math.abs(n) <= 90)) return say("خط العرض بين ‎-90 و 90.", "Latitude is between -90 and 90.");
  if (input.name === "longitude" && !(Math.abs(n) <= 180)) return say("خط الطول بين ‎-180 و 180.", "Longitude is between -180 and 180.");
  return "";
}
function check(e) {
  const input = e.target, label = input.closest?.("label");
  if (!label || !input.name) return;
  let note = label.querySelector(".field-err");
  if (!note) { note = el("small"); note.className = "field-err err"; note.setAttribute("role", "alert"); note.style.display = "block"; label.append(note); }
  note.textContent = problem(input);
  input.setCustomValidity(note.textContent); input.setAttribute("aria-invalid", String(!!note.textContent));
}
view.addEventListener("input", check); view.addEventListener("focusout", check);

// Voice mode for people who cannot read: every touch is read aloud. Typed values are never read.
const ACTION_PICS = {register_organization:"🏢", create_user:"👤", set_active:"🔐", set_membership:"🔁", set_region:"📍",
  change_password:"🔑", submit:"🤲", receive_stock:"📦", approve:"✅", reject:"❌", dispatch:"🚚", confirm:"🤝", cancel:"🚫"};
let voiceOn = localStorage.getItem("voice-mode") === "1";
const voiceButton = el("button"); voiceButton.type = "button"; voiceButton.id = "voice";
function paintVoice() {
  voiceButton.textContent = (voiceOn ? "🔊 " : "🔈 ") + say(voiceOn ? "الصوت يعمل" : "لا أقرأ؟ اضغط هنا", voiceOn ? "Voice is on" : "Can't read? Tap here");
  voiceButton.setAttribute("aria-pressed", String(voiceOn));
}
voiceButton.onclick = () => {
  voiceOn = !voiceOn; localStorage.setItem("voice-mode", voiceOn ? "1" : ""); paintVoice();
  if (voiceOn) speak(say("الصوت يعمل. اضغط أي زر أو خانة وسأقرأ لك اسمها. اضغط هنا مرة أخرى لإيقافي.", "Voice is on. Touch any button or field and I will read it. Tap here again to stop."));
  else window.speechSynthesis?.cancel();
};
document.body.append(voiceButton); paintVoice();
document.getElementById("lang").addEventListener("click", () => setTimeout(paintVoice));
// A dialog covers the page, so the voice button moves into it while it is open.
view.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (b?.classList.contains("tile")) setTimeout(() => view.querySelector("dialog[open]")?.prepend(voiceButton));
  if (voiceOn && b && !b.classList.contains("listen") && b !== voiceButton) speak(b.textContent);
});
view.addEventListener("close", () => document.body.append(voiceButton), true);
view.addEventListener("focusin", e => {
  const i = e.target;
  if (voiceOn && i.name && i.closest("label")) speak(i.closest("label").firstChild.textContent + ". " + (HINTS[i.name] ? say(...HINTS[i.name]) : ""));
});
function pictures() {
  for (const b of view.querySelectorAll(".tile:not([data-pic])")) {
    const key = Object.keys(ACTION_PICS).find(k => t(k) === b.textContent);
    b.dataset.pic = key ? ACTION_PICS[key] : "▫️";
  }
}
new MutationObserver(pictures).observe(view, {childList:true, subtree:true}); pictures();

// Picture welcome on the sign-in screen: three steps without long reading.
function welcome() {
  const f = view.querySelector(":scope > form");
  if (!f || f.querySelector(".welcome")) return;
  const list = el("ul"); list.className = "welcome";
  for (const [pic, ar, en] of [["✍️","اكتب اسمك","Your name"],["🔑","كلمة السر","Password"],["🤲","اطلب العون","Ask for aid"]]) {
    const li = el("li"); li.append(el("b", pic), el("span", say(ar, en))); list.append(li);
  }
  f.prepend(list);
}
new MutationObserver(welcome).observe(view, {childList:true, subtree:true}); welcome();
// On the sign-in screen the voice button sits above the form, so it never covers a field.
function placeVoice() {
  if (view.querySelector(":scope > form")) { if (voiceButton.parentElement !== view) view.prepend(voiceButton); }
  else if (!voiceButton.isConnected) document.body.append(voiceButton);
}
new MutationObserver(placeVoice).observe(view, {childList:true}); placeVoice();
