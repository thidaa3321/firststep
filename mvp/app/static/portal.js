/* The portal: parent view and commune officer view. */
"use strict";

const params = new URLSearchParams(location.search);
const OFFLINE = location.protocol === "file:" || params.get("offline") === "1";
const EMBEDDED = params.get("embed") === "1";
const root = document.getElementById("root");

const state = {
  view: params.get("view") === "officer" ? "officer" : "parent",
  kh: readStore("firststep-kh") === "yes",
  config: null,
  personas: [],
  parent: null,          // signed-in parent
  officer: null,         // signed-in officer
  officerCommune: "tonle-bassac",
  items: [],             // parent's requests, or the officer's cases
  route: "overview",
  error: "",
  busy: false,
  menu: false,
  search: "",
  filter: "all",
  login: { persona: null, pin: "" },
  form: newForm(),
  nameDrafts: {},        // baby names being typed, per request and notice
  upload: null,          // chosen file
  uploadConfirmed: false, // parent ticked "everything is correct" for the document
  qr: { seq: 0, expires: Date.now() + QR_SECONDS * 1000 },
  confirm: false,        // officer checkbox / parent withdraw question
};

function newForm() {
  return { tracking: [""], commune: "tonle-bassac", step: "details", agreed: false, pin: "" };
}

function readStore(key) {
  try { return sessionStorage.getItem(key); } catch { return null; }
}
function writeStore(key, value) {
  try { sessionStorage.setItem(key, value); } catch { /* private mode */ }
}

const t = (en, kh) => (state.kh ? kh : en);
const tr = (pair) => t(pair[0], pair[1]);

/* ------------------------------------------------------------ API */

async function api(method, path, body) {
  if (OFFLINE) return MockApi.call(method, path, body, state.view);
  const isForm = body instanceof FormData;
  const who = path.startsWith("/commune") ? state.officer : state.parent;
  const headers = { Accept: "application/json", "X-Requested-With": "firststeps" };
  if (method !== "GET" && who) headers["X-CSRF-Token"] = who.csrf_token;
  if (body && !isForm) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, {
      method, headers, credentials: "same-origin", cache: "no-store",
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });
  } catch {
    throw { code: "service_error" };
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw { code: data.code || "service_error", status: response.status };
  }
  return response.status === 204 ? null : response.json();
}

const signedIn = () => (state.view === "officer" ? state.officer : state.parent);
const itemId = (item) => (state.view === "officer" ? item.request_id : item.id);

async function loadItems() {
  if (!signedIn()) return;
  state.items = await api("GET", state.view === "officer" ? "/commune/cases" : "/api/requests");
  if (state.view === "parent") notifyChanges();
}

/* ------------------------------------------------------------ simulated push */

/* Stands for a phone notification from the FirstSteps mobile app. The prototype runs in a
   browser, so it is drawn on the page. It carries no family data: a real one would show on
   the lock screen. */
let seenStatus = null;  // request id -> status the parent has already been told about
let pushTimer = 0;

function notifyChanges() {
  const latest = new Map(state.items.map((i) => [i.id, i.status]));
  if (seenStatus) {
    const changed = state.items.find((i) => PUSH[i.status] && seenStatus.get(i.id) !== i.status);
    if (changed) showPush(changed);
  }
  seenStatus = latest;
}

function showPush(item) {
  const [title, text] = PUSH[item.status];
  document.getElementById("push")?.remove();
  const box = h("button", {
    id: "push", class: "push " + item.status, type: "button",
    onclick: () => { box.remove(); go("case/" + item.id); },
  },
  h("span", { class: "push-icon" }, icon("feet", 18)),
  h("span", { class: "push-text" },
    h("small", null, "FirstSteps · ", t("now", "ឥឡូវនេះ")),
    h("b", null, tr(title)),
    h("span", null, tr(text))));
  document.body.appendChild(box);
  clearTimeout(pushTimer);
  pushTimer = setTimeout(() => box.remove(), 8000);
}

/* Run an action, then reload. Shows the error if it fails. */
async function run(action) {
  if (state.busy) return;
  state.busy = true;
  state.error = "";
  render();
  try {
    await action();
    await loadItems();
  } catch (error) {
    if (error.code === "session_expired") await signedOut();
    else {
      state.error = error.code || "service_error";
      if (!error.code) console.error(error);
      await loadItems().catch(() => {});
    }
  }
  state.busy = false;
  render();
}

async function signedOut() {
  state.parent = null;
  state.officer = null;
  state.items = [];
  state.login = { persona: null, pin: "" };
  state.nameDrafts = {};
  seenStatus = null;
  if (state.view === "officer" && EMBEDDED) await officerSignIn(state.officerCommune).catch(() => {});
}

async function officerSignIn(commune) {
  state.officerCommune = commune;
  state.officer = await api("POST", "/commune/demo-login", { commune });
}

function go(route) {
  state.menu = false;
  if (location.hash.slice(1) === route) onRoute();
  else location.hash = route;
}

function onRoute() {
  state.route = location.hash.slice(1) || (state.view === "officer" && EMBEDDED ? "requests" : "overview");
  state.error = "";
  state.confirm = false;
  state.upload = null;
  state.uploadConfirmed = false;
  state.nameDrafts = {};
  state.search = "";
  state.filter = "all";
  const [name, from] = state.route.split("/");
  if (name === "new") {
    state.form = newForm();
    // "Fix number" on a refused request: start from that request's numbers and office.
    const refused = from && state.items.find((i) => i.id === from && i.status === "rejected");
    // Demo: otherwise start with this parent's own sample numbers, so nobody has to invent one.
    const persona = state.parent && state.personas.find((p) => p.ref === state.parent.ref);
    if (refused) {
      state.form.tracking = [...refused.tracking_numbers];
      state.form.commune = refused.commune;
    } else if (persona) state.form.tracking = [...persona.tracking];
  }
  render();
  window.scrollTo(0, 0);
}

/* ------------------------------------------------------------ shared pieces */

const communeName = (id) => {
  const c = state.config.communes.find((x) => x.id === id);
  return c ? t(c.name, c.kh) : id;
};

const when = (iso) => new Intl.DateTimeFormat(state.kh ? "km-KH" : "en-GB", {
  timeZone: "Asia/Phnom_Penh", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
}).format(new Date(iso));

function brand() {
  return h("div", { class: "brand" },
    h("div", { class: "brandmark" }, icon("feet", 29)),
    h("div", null,
      h("strong", null, "FirstSteps", h("span", null, ".")),
      h("small", null, t("Birth registration", "ការចុះបញ្ជីកំណើត"))));
}

function languageButton() {
  return h("button", {
    class: "language",
    "aria-label": state.kh ? "Switch to English" : "ប្តូរទៅភាសាខ្មែរ",
    onclick: () => {
      state.kh = !state.kh;
      writeStore("firststep-kh", state.kh ? "yes" : "no");
      render();
    },
  }, icon("globe", 17), state.kh ? "English" : "ខ្មែរ");
}

function errorBox() {
  if (!state.error) return null;
  return h("div", { role: "alert", class: "error" },
    icon("info", 17),
    h("span", null, tr(ERRORS[state.error] || ERRORS.service_error)),
    h("button", { "aria-label": t("Dismiss", "បិទ"), onclick: () => { state.error = ""; render(); } }, icon("close", 16)));
}

function badge(status) {
  return h("span", { class: "badge " + status }, h("span"), tr(STATUS[status]));
}

function sim(text) {
  return h("span", { class: "sim-tag" }, text);
}

/* The PIN never leaves the browser: it stands for the CamDigiKey app on the phone. */
function pinPad(holder, onDone, buttonText) {
  if (!holder.pin) holder.pin = SAMPLE_PIN;  // demo only: the sample PIN is filled in
  const input = h("input", {
    class: "pin-input", type: "password", inputmode: "numeric", autocomplete: "off",
    maxlength: "6", value: holder.pin, "aria-label": t("Enter sample PIN", "បញ្ចូលលេខ PIN គំរូ"),
    oninput: (e) => { holder.pin = e.target.value.replace(/\D/g, ""); e.target.value = holder.pin; sync(); },
  });
  const done = h("button", { class: "primary", type: "submit" }, icon("shield", 17), buttonText);
  const sync = () => { done.disabled = holder.pin.length !== 6 || state.busy; };
  const press = (key) => {
    holder.pin = key === "⌫" ? holder.pin.slice(0, -1) : (holder.pin + key).slice(0, 6);
    input.value = holder.pin;
    sync();
  };
  sync();
  return h("form", {
    class: "pinpad",
    onsubmit: (e) => {
      e.preventDefault();
      const ok = holder.pin === SAMPLE_PIN;
      holder.pin = "";
      if (ok) onDone();
      else { state.error = "pin_invalid"; render(); }
    },
  },
  h("div", { class: "sample-pin" }, h("span", null, t("Sample PIN", "លេខ PIN គំរូ")), h("b", null, SAMPLE_PIN)),
  input,
  h("div", { class: "keys" },
    ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫"].map((k) =>
      k ? h("button", { type: "button", class: "key", onclick: () => press(k) }, k) : h("span"))),
  done);
}

/* ------------------------------------------------------------ sign-in */

/* The sign-in QR code is only good for QR_SECONDS, then a new one replaces it. */
function qrText() {
  const left = Math.max(0, Math.ceil((state.qr.expires - Date.now()) / 1000));
  return t(`New code in ${left} s`, `កូដថ្មីក្នុងរយៈពេល ${left} វិនាទី`);
}

setInterval(() => {
  if (Date.now() >= state.qr.expires) {
    state.qr = { seq: state.qr.seq + 1, expires: Date.now() + QR_SECONDS * 1000 };
    const img = document.getElementById("qr-img");
    if (img) img.src = "/api/demo/qr.svg?v=" + state.qr.seq;
  }
  const timer = document.getElementById("qr-timer");
  if (timer) timer.textContent = qrText();
}, 1000);

function parentSignIn() {
  const persona = state.login.persona;
  const card = persona
    ? h("section", { class: "identity-card" },
      sim(t("Simulated CamDigiKey phone", "ទូរស័ព្ទ CamDigiKey គំរូ")),
      h("h2", null, t(persona.name, persona.kh)),
      h("p", null, t("Enter the sample PIN to confirm it is you. Never type a real PIN here.", "បញ្ចូលលេខ PIN គំរូដើម្បីបញ្ជាក់ថាជាអ្នក។ កុំបញ្ចូលលេខ PIN ពិត។")),
      errorBox(),
      pinPad(state.login, () => run(async () => {
        state.parent = await api("POST", "/api/auth/demo-login", { parent_ref: persona.ref });
        go("overview");
      }), t("Confirm identity", "បញ្ជាក់អត្តសញ្ញាណ")),
      h("button", { class: "textbtn", onclick: () => { state.login = { persona: null, pin: "" }; state.error = ""; render(); } },
        t("Back to QR code", "ត្រឡប់ទៅលេខកូដ QR")))
    : h("section", { class: "identity-card" },
      sim(t("Simulated CamDigiKey", "CamDigiKey គំរូ")),
      h("h2", null, t("Scan to sign in", "ស្កេនដើម្បីចូលប្រើ")),
      h("div", { class: "qr-frame" },
        OFFLINE
          ? h("div", { class: "qr-offline" }, icon("shield", 56))
          : h("img", { id: "qr-img", src: "/api/demo/qr.svg?v=" + state.qr.seq, alt: t("Demo sign-in QR code", "លេខកូដ QR គំរូ"), width: "165", height: "165" })),
      !OFFLINE && h("p", { id: "qr-timer", class: "qr-timer" }, qrText()),
      h("p", null, t("Choose who is scanning:", "ជ្រើសរើសអ្នកស្កេន៖")),
      errorBox(),
      h("div", { class: "personas" }, state.personas.filter((p) => !p.hidden).map((p) =>
        h("button", {
          class: "persona", "data-ref": p.ref,
          onclick: () => { state.login = { persona: p, pin: "" }; state.error = ""; render(); },
        },
        h("span", { class: "avatar" }, p.name.slice(0, 1)),
        h("span", null, h("b", null, t(p.name, p.kh))),
        icon("chevron", 16)))));

  return h("main", { class: "signin-shell" },
    h("div", { class: "signin-wrap" },
      h("div", { class: "signin-top" }, brand(), languageButton()),
      h("div", { class: "signin-grid" },
        h("section", { class: "signin-hero" },
          h("div", null,
            h("span", { class: "eyeline" }, t("PARENT PORTAL", "ផតថលឪពុកម្តាយ")),
            h("h1", null, t("Your family’s first step.", "ជំហានដំបូងរបស់គ្រួសារអ្នក")),
            h("p", null, t("One approval, one birth certificate. Collect it in a single visit.", "យល់ព្រមម្តង ទទួលសំបុត្រកំណើតក្នុងការមកតែម្តង។"))),
          h("div", { class: "signin-art", role: "img", "aria-label": t("A stork flying over a riverside village", "សត្វកុកហោះពីលើភូមិមាត់ទន្លេ") })),
        h("div", { class: "signin-content" }, card))));
}

function officerSignInScreen() {
  return h("main", { class: "entry" },
    h("div", { class: "entrybox" },
      brand(),
      h("div", { class: "entry-art" }),
      sim(t("Mock commune system", "ប្រព័ន្ធឃុំ ឬសង្កាត់គំរូ")),
      h("h1", null, t("Officer workspace", "កន្លែងធ្វើការរបស់មន្ត្រី")),
      errorBox(),
      communeSelect((id) => { state.officerCommune = id; }),
      h("button", { class: "primary", disabled: state.busy, onclick: () => run(async () => { await officerSignIn(state.officerCommune); go("requests"); }) },
        icon("building", 17), t("Start demo session", "ចាប់ផ្តើមសាកល្បង"))));
}

function communeSelect(onChange) {
  return h("label", { class: "field" }, t("Commune or sangkat", "ឃុំ ឬសង្កាត់"),
    h("select", { value: state.officerCommune, disabled: state.busy, onchange: (e) => onChange(e.target.value) },
      state.config.communes.map((c) => h("option", { value: c.id }, t(c.name, c.kh)))));
}

/* ------------------------------------------------------------ lists */

function rows(items) {
  if (!items.length) {
    return h("div", { class: "rows" }, h("p", { class: "empty" },
      state.view === "officer"
        ? t("No cases yet. They appear here as soon as a parent approves.", "មិនទាន់មានសំណើ។")
        : t("No requests yet.", "មិនទាន់មានសំណើ។")));
  }
  return h("div", { class: "rows" }, items.map((item) =>
    h("button", { class: "request-row", onclick: () => go("case/" + itemId(item)) },
      h("span", { class: "doc-icon " + (item.status === "ready" ? "peach" : "mint") }, icon("file", 22)),
      h("span", { class: "row-text" },
        h("b", null, item.tracking_numbers.length > 1
          ? t(`Birth certificates · ${item.tracking_numbers.length} children`, `សំបុត្រកំណើត · កូន ${item.tracking_numbers.length} នាក់`)
          : t("Birth certificate", "សំបុត្រកំណើត")),
        h("small", null, item.reference, " · ", communeName(item.commune))),
      badge(item.status),
      icon("chevron", 17))));
}

function guide(full) {
  const steps = [
    ["file", t("Start a request", "បង្កើតសំណើ"), t("Use your hospital birth notice.", "ប្រើលិខិតជូនដំណឹងកំណើតពីមន្ទីរពេទ្យ។")],
    ["shield", t("Approve once", "យល់ព្រមម្តង"), t("Allow your commune to verify records.", "អនុញ្ញាតឱ្យឃុំ ឬសង្កាត់ផ្ទៀងផ្ទាត់ទិន្នន័យ។")],
    ["building", t("Collect in person", "ទៅទទួលដោយផ្ទាល់"), t("Visit when your certificate is ready.", "ទៅទទួលនៅពេលសំបុត្រកំណើតរួចរាល់។")],
  ];
  const faq = [
    [t("What do I need to start?", "តើខ្ញុំត្រូវការអ្វីខ្លះ?"), t("A CamDigiKey account, the hospital tracking number for each child, and your commune. One approval covers twins.", "គណនី CamDigiKey លេខតាមដានសម្រាប់កូនម្នាក់ៗ និងឃុំ ឬសង្កាត់របស់អ្នក។")],
    [t("What if a record is missing?", "បើខ្វះឯកសារ តើត្រូវធ្វើដូចម្តេច?"), t("Open the request marked “Action needed” and send only the item the office asks for.", "បើកសំណើដែលត្រូវបំពេញបន្ថែម ហើយផ្តល់តែឯកសារដែលបានស្នើសុំ។")],
    [t("Can I withdraw my approval?", "តើខ្ញុំអាចដកការយល់ព្រមបានទេ?"), t("Yes, until MOI releases the data.", "បាន មុនពេល MOI ផ្តល់ទិន្នន័យ។")],
    [t("Where do family records go?", "តើទិន្នន័យគ្រួសាររក្សានៅឯណា?"), t("MOI sends the approved fields straight to your commune. FirstSteps keeps only your approval and the case status.", "MOI ផ្តល់ទិន្នន័យទៅឃុំ ឬសង្កាត់ដោយផ្ទាល់។ FirstSteps រក្សាទុកតែការយល់ព្រម និងស្ថានភាព។")],
  ];
  return h("section", { class: "panel guide " + (full ? "full" : "") },
    h("div", { class: "panelhead" }, h("h2", null, t("How it works", "របៀបដំណើរការ")), icon("book", 18)),
    h("ol", { class: "guide-list" }, steps.map(([name, title, text], i) =>
      h("li", null, h("span", { class: "guide-icon g" + i }, icon(name, 19)), h("div", null, h("b", null, title), h("small", null, text))))),
    full && h("div", { class: "faq" }, faq.map(([q, a]) => h("details", null, h("summary", null, q), h("p", null, a)))));
}

function overview() {
  const officer = state.view === "officer";
  const items = state.items;
  const open = items.filter((i) => ["received", "checked", "review", "missing"].includes(i.status)).length;
  const ready = items.filter((i) => i.status === "ready").length;
  const collected = items.filter((i) => i.status === "collected").length;
  const stat = (name, value, label, colour) => h("div", { class: "stat" },
    h("span", { class: "tile " + colour }, icon(name, 22)),
    h("div", null, h("strong", null, String(value).padStart(2, "0")), h("small", null, label)));
  return [
    h("div", { class: "heading" },
      h("div", { class: "eyeline" }, h("span", { class: "rule" }), officer ? t("COMMUNE OFFICE", "ការិយាល័យឃុំ ឬសង្កាត់") : t("FAMILY WORKSPACE", "កន្លែងសម្រាប់គ្រួសារ")),
      h("h1", null, officer ? t("Commune overview", "ទិដ្ឋភាពទូទៅ") : t("Welcome, ", "សូមស្វាគមន៍ ") + t(state.parent.name, state.parent.kh), h("span", { class: "heading-dot" }, "."))),
    h("section", { class: "hero" },
      h("div", { class: "hero-art", role: "img", "aria-label": t("A stork carrying a newborn over a Cambodian riverside village", "សត្វកុកនាំទារកហោះលើភូមិមាត់ទន្លេ") }),
      h("div", { class: "hero-copy" },
        h("h2", null, officer ? t("Manage birth registrations.", "គ្រប់គ្រងការចុះបញ្ជីកំណើត") : t("A first step for your little one.", "ជំហានដំបូងសម្រាប់កូនតូចរបស់អ្នក")),
        h("p", null, officer ? t("Check records, request approved data and issue certificates.", "ពិនិត្យសំណើ ផ្ទៀងផ្ទាត់ទិន្នន័យ និងចេញសំបុត្រកំណើត។") : t("Request a birth certificate online, then collect it in one visit.", "ដាក់សំណើតាមអនឡាញ រួចទៅទទួលតែម្តង។")),
        h("button", { class: "primary", onclick: () => go(officer ? "requests" : "new") },
          icon(officer ? "list" : "plus", 18), officer ? t("Open case queue", "បើកបញ្ជីសំណើ") : t("New request", "សំណើថ្មី")))),
    h("div", { class: "stats" },
      stat("list", items.length, t("Total requests", "សំណើសរុប"), "mint"),
      stat("clock", open, t("In progress", "កំពុងដំណើរការ"), "blue"),
      stat("checks", ready, t("Ready to collect", "អាចទៅទទួលបាន"), "peach"),
      stat("check", collected, t("Collected", "បានទទួលរួច"), "mint")),
    h("div", { class: "lower" },
      h("section", { class: "panel recent" },
        h("div", { class: "panelhead" }, h("h2", null, t("Recent requests", "សំណើថ្មីៗ")),
          h("button", { class: "textbtn", onclick: () => go("requests") }, t("View all", "មើលទាំងអស់"), icon("chevron", 15))),
        rows(items.slice(0, 3))),
      guide(false)),
  ];
}

function listPage() {
  const officer = state.view === "officer";
  const matches = () => state.items.filter((i) =>
    (state.filter === "all" || state.filter === i.status)
    && (i.reference + " " + i.tracking_numbers.join(" ")).toLowerCase().includes(state.search.toLowerCase()));
  const results = h("div", null, rows(matches()));
  return [
    h("div", { class: "pageheading" },
      h("h1", null, officer ? t("Case queue", "បញ្ជីសំណើ") : t("My requests", "សំណើរបស់ខ្ញុំ")),
      !officer && h("button", { class: "primary", onclick: () => go("new") }, icon("plus", 18), t("New request", "សំណើថ្មី"))),
    h("section", { class: "panel" },
      h("div", { class: "tools" },
        h("label", { class: "search" },
          h("input", {
            id: "search", "aria-label": t("Search requests", "ស្វែងរកសំណើ"),
            placeholder: t("Search by reference or tracking number", "ស្វែងរកតាមលេខសំណើ"), value: state.search,
            oninput: (e) => { state.search = e.target.value; results.replaceChildren(rows(matches())); },
          })),
        h("select", { "aria-label": t("Filter by status", "ច្រោះតាមស្ថានភាព"), value: state.filter, onchange: (e) => { state.filter = e.target.value; render(); } },
          h("option", { value: "all" }, t("All statuses", "ស្ថានភាពទាំងអស់")),
          Object.entries(STATUS).map(([key, label]) => h("option", { value: key }, tr(label))))),
      results),
  ];
}

/* ------------------------------------------------------------ new request */

function newRequest() {
  const form = state.form;
  const numbers = form.tracking.map((n) => n.trim().toUpperCase());

  if (form.step === "pin") {
    return h("section", { class: "form-card" },
      sim(t("Simulated CamDigiKey phone", "ទូរស័ព្ទ CamDigiKey គំរូ")),
      h("h2", null, t("Approve with your PIN", "យល់ព្រមដោយលេខ PIN")),
      errorBox(),
      pinPad(form, () => run(async () => {
        const created = await api("POST", "/api/requests", { tracking_numbers: numbers, commune_id: form.commune, approved: true });
        go("case/" + created.id);
      }), t("Approve", "យល់ព្រម")),
      h("button", { class: "textbtn", onclick: () => { form.step = "review"; state.error = ""; render(); } }, t("Back", "ត្រឡប់ក្រោយ")));
  }

  if (form.step === "review") {
    const approve = h("button", { class: "primary", disabled: !form.agreed, onclick: () => { form.step = "pin"; state.error = ""; render(); } },
      icon("shield", 16), t("Approve with PIN", "យល់ព្រមដោយ PIN"));
    return h("section", { class: "form-card" },
      h("div", { class: "eyeline" }, t("NEW REQUEST · 2 OF 2", "សំណើថ្មី · ២/២")),
      h("h2", null, t("Review your approval", "ពិនិត្យការយល់ព្រមរបស់អ្នក")),
      h("p", null, t("This lets MOI share the information below with this office, for birth registration only.", "ការយល់ព្រមនេះអនុញ្ញាតឱ្យ MOI ផ្តល់ព័ត៌មានខាងក្រោមទៅការិយាល័យនេះ សម្រាប់ការចុះបញ្ជីកំណើតប៉ុណ្ណោះ។")),
      h("dl", null,
        h("dt", null, t("Receiving office", "ការិយាល័យទទួល")), h("dd", null, communeName(form.commune)),
        h("dt", null, t("Birth notices", "លិខិតជូនដំណឹងកំណើត")), h("dd", null, numbers.join(", ")),
        h("dt", null, t("Information shared", "ព័ត៌មានដែលចែករំលែក")),
        h("dd", null, h("ul", null, SHARED_FIELDS.map((f) => h("li", null, tr(f)))))),
      h("div", { class: "info" }, icon("shield"), h("span", null, t("You can withdraw until the data is released. FirstSteps never receives your family records.", "អ្នកអាចដកការយល់ព្រមមុនពេលផ្តល់ទិន្នន័យ។ FirstSteps មិនទទួលទិន្នន័យគ្រួសាររបស់អ្នកទេ។"))),
      h("label", { class: "check" },
        h("input", { type: "checkbox", id: "agree", checked: form.agreed, onchange: (e) => { form.agreed = e.target.checked; approve.disabled = !form.agreed; } }),
        t("I approve this for the listed birth notice(s).", "ខ្ញុំយល់ព្រមសម្រាប់លិខិតជូនដំណឹងកំណើតខាងលើ។")),
      h("div", { class: "actions" }, approve,
        h("button", { class: "secondary", onclick: () => { form.step = "details"; form.agreed = false; render(); } }, t("Edit details", "កែព័ត៌មាន"))));
  }

  return h("section", { class: "form-card" },
    h("div", { class: "eyeline" }, t("NEW REQUEST · 1 OF 2", "សំណើថ្មី · ១/២")),
    h("h2", null, t("Enter birth notice details", "បញ្ចូលព័ត៌មានលិខិតជូនដំណឹងកំណើត")),
    h("p", null, t("Use the tracking number on each child’s hospital birth notice.", "ប្រើលេខតាមដានលើលិខិតជូនដំណឹងកំណើតរបស់កូនម្នាក់ៗ។")),
    h("form", {
      onsubmit: (e) => {
        e.preventDefault();
        const clean = form.tracking.map((n) => n.trim().toUpperCase());
        if (new Set(clean).size !== clean.length || !clean.every((n) => /^BIRTH-NOTICE-\d{4}$/.test(n))) state.error = "invalid_request";
        else { state.error = ""; form.step = "review"; }
        render();
      },
    },
    form.tracking.map((value, i) => h("div", { class: "field" },
      h("label", { for: "track" + i }, t("Tracking number · Child ", "លេខតាមដាន · កូន "), String(i + 1)),
      h("div", { class: "field-row" },
        h("input", { id: "track" + i, autocomplete: "off", maxlength: "17", required: true, placeholder: "BIRTH-NOTICE-0007", value, oninput: (e) => { form.tracking[i] = e.target.value; } }),
        form.tracking.length > 1 && h("button", { type: "button", class: "iconbtn", "aria-label": t("Remove child", "លុបកូន"), onclick: () => { form.tracking.splice(i, 1); render(); } }, icon("trash"))))),
    form.tracking.length < state.config.max_children && h("button", { type: "button", class: "textbtn", onclick: () => { form.tracking.push(""); render(); } },
      icon("plus", 16), t("Add another child", "បន្ថែមកូនម្នាក់ទៀត")),
    h("label", { class: "field" }, t("Receiving commune or sangkat", "ឃុំ ឬសង្កាត់ទទួលសំណើ"),
      h("select", { value: form.commune, onchange: (e) => { form.commune = e.target.value; } },
        state.config.communes.map((c) => h("option", { value: c.id }, t(c.name, c.kh))))),
    errorBox(),
    h("div", { class: "actions" },
      h("button", { type: "submit", class: "primary" }, t("Review request", "ពិនិត្យសំណើ")),
      h("button", { type: "button", class: "secondary", onclick: () => go("overview") }, t("Cancel", "បោះបង់")))));
}

/* ------------------------------------------------------------ parent: one request */

/* Green: finished. Yellow: the latest step while the request is not finished yet (including
   "ready", which still waits for collection). Red: a problem that ends the request.
   Grey: the parent withdrew. */
const PROBLEM_EVENTS = new Set(["rejected", "duplicate", "conflict"]);
const WAITING_STATUSES = new Set(["received", "checked", "review", "missing", "ready"]);

function stepKind(code, latest, status) {
  if (PROBLEM_EVENTS.has(code)) return "problem";
  if (code === "withdrawn") return "stopped";
  if (latest && WAITING_STATUSES.has(status)) return "current";
  return "done";
}

const STEP_ICON = { done: "check", current: "clock", problem: "close", stopped: "close" };

const CLOSED_STATUSES = new Set(["rejected", "duplicate", "conflict", "withdrawn"]);

function timeline(events, status) {
  // A closed request shows only why it closed.
  const shown = CLOSED_STATUSES.has(status) ? events.filter((e) => e.code === status).slice(-1) : events;
  return h("ol", { class: "timeline" }, [...shown].reverse().map((event, i) => {
    const kind = stepKind(event.code, i === 0, status);
    return h("li", { class: "step " + kind },
      h("span", { class: "step-mark " + kind }, icon(STEP_ICON[kind], 15)),
      h("div", null, h("b", null, tr(EVENTS[event.code])), h("small", null, when(event.at))));
  }));
}

function sampleDocument() {
  const text = "%PDF-1.4\n% FirstSteps sample marriage certificate. Synthetic. Not a real document.\n";
  return new File([text], "sample-marriage-certificate.pdf", { type: "application/pdf" });
}

/* Before anything goes to the commune, the parent confirms it is correct. */
function confirmCorrect(id, holder, sync) {
  return h("div", { class: "confirm-correct" },
    h("p", null, icon("info", 16), h("span", null, t("Please make sure everything is correct. The commune officer will use exactly what you send.",
      "សូមប្រាកដថាព័ត៌មានទាំងអស់ត្រឹមត្រូវ។ មន្ត្រីឃុំ ឬសង្កាត់នឹងប្រើព័ត៌មានដែលអ្នកផ្ញើដដែល។"))),
    h("label", { class: "check" },
      h("input", { type: "checkbox", id, checked: !!holder.confirmed, onchange: (e) => { holder.confirmed = e.target.checked; sync(); } }),
      t("I have checked that everything is correct.", "ខ្ញុំបានពិនិត្យថាព័ត៌មានទាំងអស់ត្រឹមត្រូវ។")));
}

function sendDocument(request, file) {
  return run(async () => {
    const data = new FormData();
    data.set("item", "marriage_certificate");
    data.set("file", file);
    await api("POST", `/api/requests/${request.id}/uploads`, data);
    state.upload = null;
    state.uploadConfirmed = false;
  });
}

/* The birth notice had no name: the parent gives one, the commune reviews it. */
function nameRequest(request, item) {
  const tracking = item.slice("child_name:".length);
  const key = request.id + ":" + tracking;
  const draft = state.nameDrafts[key] ||= { surname: "", given_name: "", confirmed: false };
  const sendId = "send-name-" + tracking;
  const tickId = "confirm-name-" + tracking;
  const sync = () => {
    const send = document.getElementById(sendId);
    if (send) send.disabled = state.busy || !draft.confirmed;
    const tick = document.getElementById(tickId);
    if (tick) tick.checked = !!draft.confirmed;
  };
  // Changing the name after ticking means it has to be checked again.
  const field = (name, label) => h("label", { class: "field" }, label,
    h("input", { type: "text", id: name + "-" + tracking, maxlength: 100, required: true,
      value: draft[name], autocomplete: "off", oninput: (e) => { draft[name] = e.target.value; draft.confirmed = false; sync(); } }));
  return h("form", { class: "actionbox needed name-request", onsubmit: (e) => {
    e.preventDefault();
    if (!draft.confirmed) return;
    run(async () => {
      await api("POST", `/api/requests/${request.id}/child-name`, { tracking, surname: draft.surname, given_name: draft.given_name });
      delete state.nameDrafts[key];
    });
  } },
    h("h3", null, icon("file", 19), t("Needed from you: baby’s name", "ត្រូវការពីអ្នក៖ ឈ្មោះទារក")),
    h("p", null, t("The birth notice has no name yet. Enter your baby’s name for the commune officer to review.", "លិខិតជូនដំណឹងកំណើតមិនទាន់មានឈ្មោះ។ សូមបំពេញឈ្មោះកូនសម្រាប់មន្ត្រីឃុំ ឬសង្កាត់ពិនិត្យ។")),
    h("p", null, t("Birth notice: ", "លេខតាមដាន៖ "), h("b", null, tracking)),
    field("surname", t("Surname", "នាមត្រកូល")),
    field("given_name", t("Given name", "នាមខ្លួន")),
    confirmCorrect(tickId, draft, sync),
    h("button", { class: "primary", type: "submit", id: sendId, disabled: state.busy || !draft.confirmed }, t("Send name for review", "ផ្ញើឈ្មោះឱ្យមន្ត្រីពិនិត្យ")));
}

function parentDetail(request) {
  const holder = { get confirmed() { return state.uploadConfirmed; }, set confirmed(v) { state.uploadConfirmed = v; } };
  const syncUpload = () => {
    const sample = document.getElementById("send-sample");
    if (sample) sample.disabled = state.busy || !state.uploadConfirmed;
    const own = document.getElementById("send-doc");
    if (own) own.disabled = state.busy || !state.upload || !state.uploadConfirmed;
  };
  const send = h("button", { class: "primary", id: "send-doc", disabled: state.busy || !state.upload || !state.uploadConfirmed, onclick: () => sendDocument(request, state.upload) },
    t("Send document", "ផ្ញើឯកសារ"));
  const item = "marriage_certificate";
  return [
    request.status === "ready" && h("div", { class: "pickup" },
      h("span", null, t("Ready! Show this pickup code at ", "រួចរាល់! បង្ហាញលេខកូដនេះនៅ "), communeName(request.commune)),
      h("output", null, request.pickup_code)),
    request.status === "rejected" && h("div", { class: "actionbox refused" },
      h("h3", null, t("Check your tracking number", "សូមពិនិត្យលេខតាមដាន")),
      h("p", null, t("Please use the correct tracking number from your child’s birth notice.", "សូមប្រើលេខតាមដានត្រឹមត្រូវនៅលើលិខិតជូនដំណឹងកំណើតរបស់កូនអ្នក។")),
      h("button", { class: "primary", id: "fix-number", onclick: () => go("new/" + request.id) }, icon("file", 17), t("Fix number", "កែលេខតាមដាន"))),
    request.status === "missing" && request.missing_items.filter((m) => m.startsWith("child_name:")).map((m) => nameRequest(request, m)),
    request.status === "missing" && request.missing_items.includes(item) && h("div", { class: "actionbox needed" },
      h("h3", null, icon("upload", 19), t("Needed from you: ", "ត្រូវការពីអ្នក៖ "), tr(MISSING_ITEMS[item] || [item, item])),
      h("p", null, t("MOI has no record of this document, so please send it.", "MOI មិនមានកំណត់ត្រាឯកសារនេះទេ។ សូមផ្ញើឯកសារនេះ។")),
      h("label", { class: "field" }, t("Choose your file (PDF, JPG, PNG · 5 MB)", "ជ្រើសរើសឯកសារ (PDF, JPG, PNG · 5 MB)"),
        h("input", { type: "file", accept: ".pdf,.jpg,.jpeg,.png", onchange: (e) => { state.upload = e.target.files[0] || null; state.uploadConfirmed = false; render(); } })),
      confirmCorrect("confirm-doc", holder, syncUpload),
      h("div", { class: "chips" },
        send,
        h("button", { class: "secondary", id: "send-sample", disabled: state.busy || !state.uploadConfirmed, onclick: () => sendDocument(request, sampleDocument()) },
          icon("file", 17), t("Demo: send sample certificate", "សាកល្បង៖ ផ្ញើសំបុត្រគំរូ")))),
    h("div", { class: "detail-grid" },
      h("section", { class: "panel" },
        h("div", { class: "panelhead" }, h("h2", null, t("Request timeline", "ដំណើរការសំណើ")), badge(request.status)),
        timeline(request.events, request.status)),
      h("aside", { class: "panel summary" },
        h("h2", null, t("Approval details", "ព័ត៌មានការយល់ព្រម")),
        h("dl", null,
          h("dt", null, t("Receiving office", "ការិយាល័យទទួល")), h("dd", null, communeName(request.commune)),
          h("dt", null, t("Tracking numbers", "លេខតាមដាន")), h("dd", null, request.tracking_numbers.join(", ")),
          h("dt", null, t("Data release", "ការផ្តល់ទិន្នន័យ")),
          h("dd", null, request.released ? t("Released to the commune", "បានផ្តល់ទៅឃុំ ឬសង្កាត់") : t("Not released", "មិនទាន់ផ្តល់"))),
        request.can_withdraw && (state.confirm
          ? h("div", { class: "actionbox" },
            h("p", null, t("Withdraw this approval and close the request?", "ដកការយល់ព្រម និងបិទសំណើនេះ?")),
            h("div", { class: "chips" },
              h("button", { class: "danger", disabled: state.busy, onclick: () => run(async () => { await api("POST", `/api/requests/${request.id}/withdraw`); state.confirm = false; }) }, t("Yes, withdraw", "បាទ/ចាស ដកសំណើ")),
              h("button", { class: "secondary", onclick: () => { state.confirm = false; render(); } }, t("Keep request", "រក្សាសំណើ"))))
          : h("button", { class: "secondary", onclick: () => { state.confirm = true; render(); } }, t("Withdraw approval", "ដកការយល់ព្រម"))))),
  ];
}

/* ------------------------------------------------------------ officer: one case */

const SOURCES = {
  notice: ["Hospital birth notice", "លិខិតពីមន្ទីរពេទ្យ"],
  moi: ["MOI via CamDX sandbox", "ក្រសួងមហាផ្ទៃ តាម CamDX"],
  team: ["Added by team (mock)", "បន្ថែមដោយក្រុម (គំរូ)"],
  parent: ["Name from parent", "ឈ្មោះពីឪពុកម្តាយ"],
  upload: ["Parent upload", "ឯកសារពីឪពុកម្តាយ"],
  commune: ["Commune records", "កំណត់ត្រាឃុំ ឬសង្កាត់"],
};
const source = (key) => h("span", { class: "source " + key }, tr(SOURCES[key]));

function fields(pairs) {
  return h("dl", { class: "fields" }, pairs.map(([label, value]) => [h("dt", null, label), h("dd", null, value)]));
}

/* A value the team added because the CamDX sandbox does not hold it. */
const added = (record, key, value) => (record.added_by_team || []).includes(key)
  ? h("span", { class: "team-value" }, value ?? "", h("sup", { title: "Added by the FirstSteps team (mock data)" }, " *"))
  : (value ?? t("Not held by MOI", "ក្រសួងមហាផ្ទៃមិនមាន"));

function releasedData(item) {
  if (!item.data) return null;
  const data = item.data;
  const anyAdded = [...(data.children || []), ...(data.parents || [])].some((r) => (r.added_by_team || []).length);
  return h("section", { class: "panel record" },
    h("div", { class: "panelhead" },
      h("h2", null, t("Certificate data", "ទិន្នន័យសំបុត្រកំណើត")),
      sim(t("MOI data from the CamDX sandbox", "ទិន្នន័យក្រសួងមហាផ្ទៃ ពី CamDX"))),
    h("p", null, t("Received signed from MOI. The signature was checked. Nothing here was retyped.", "ទទួលពីក្រសួងមហាផ្ទៃ ដោយមានហត្ថលេខា ដែលបានផ្ទៀងផ្ទាត់រួច។")),
    anyAdded && h("p", { class: "team-note" }, h("b", null, "* "),
      t("Added by the FirstSteps team (mock data): the CamDX sandbox does not hold this.", "បន្ថែមដោយក្រុម FirstSteps (ទិន្នន័យគំរូ)៖ CamDX មិនមានទិន្នន័យនេះទេ។")),
    (data.children || []).map((c, i) => h("div", { class: "block" },
      h("h3", null, t("Child ", "កូន "), String(i + 1), source(c.source === "team" ? "team" : "moi")),
      fields([
        [t("Name on birth notice", "ឈ្មោះលើលិខិតជូនដំណឹង"), c.child_name
          ? added(c, "child_name", t(c.child_name, c.child_name_kh || c.child_name))
          : h("i", null, t("Not named yet", "មិនទាន់មានឈ្មោះ"))],
        [t("Sex", "ភេទ"), added(c, "sex", c.sex)],
        [t("Born", "ថ្ងៃកំណើត"), added(c, "date_of_birth", c.date_of_birth)],
        [t("Time", "ម៉ោង"), added(c, "time_of_birth", c.time_of_birth)],
        [t("Weight", "ទម្ងន់"), added(c, "birth_weight_g", c.birth_weight_g ? `${c.birth_weight_g} g` : null)],
        [t("Place", "ទីកន្លែង"), added(c, "place_of_birth", c.place_of_birth)], [t("Birth notice", "លេខតាមដាន"), c.tracking],
      ]))),
    (data.parents || []).map((p) => h("div", { class: "block" },
      h("h3", null, p.role === "mother" ? t("Mother", "ម្តាយ") : t("Father", "ឪពុក"), source(p.source === "team" ? "team" : "moi")),
      fields([
        [t("Name", "ឈ្មោះ"), added(p, "name", t(p.name, p.name_kh || p.name))],
        [t("Born", "ថ្ងៃកំណើត"), added(p, "date_of_birth", p.date_of_birth)],
        [t("Nationality", "សញ្ជាតិ"), added(p, "nationality", p.nationality)],
        [t("ID number", "លេខអត្តសញ្ញាណ"), added(p, "id_number", p.id_number)],
        [t("Address", "អាសយដ្ឋាន"), added(p, "address", p.address)],
      ]))),
    data.marriage && h("div", { class: "block" },
      h("h3", null, t("Parents' marriage", "អាពាហ៍ពិពាហ៍"), source("moi")),
      fields([[t("Certificate", "សំបុត្រ"), data.marriage.certificate_no], [t("Date", "កាលបរិច្ឆេទ"), data.marriage.date]])),
    item.gaps.map((gap) => {
      if (gap.code.startsWith("child_name:")) {
        const tracking = gap.code.slice("child_name:".length);
        const name = (item.names || {})[tracking];
        return h("div", { class: "block gap" },
          h("h3", null, t("Baby’s name", "ឈ្មោះទារក"), source("parent")),
          h("p", null, tracking),
          !name || name.state === "rejected"
            ? h("p", null, t("Not on the birth notice. Waiting for the parent to give a name.", "មិនមានលើលិខិតជូនដំណឹង។ កំពុងរង់ចាំឪពុកម្តាយផ្តល់ឈ្មោះ។"))
            : h("div", null,
              fields([[t("Surname", "នាមត្រកូល"), name.surname], [t("Given name", "នាមខ្លួន"), name.given_name]]),
              h("p", null, name.state === "accepted" ? t("Accepted", "បានទទួលយក") : t("Waiting for your review", "រង់ចាំការពិនិត្យ"))));
      }
      const index = item.uploads.map((u) => u.item).lastIndexOf(gap.code);
      const upload = item.uploads[index];
      return h("div", { class: "block gap" },
        h("h3", null, t(gap.label, gap.kh), source("upload")),
        !upload || upload.state === "rejected"
          ? h("p", null, t("Not in MOI. Waiting for the parent to send it.", "MOI មិនមានទិន្នន័យ។ កំពុងរង់ចាំឪពុកម្តាយ។"))
          : h("p", null,
            OFFLINE
              ? upload.name
              : h("a", { href: `/commune/cases/${item.request_id}/uploads/${index}`, download: true }, t("Open document", "បើកឯកសារ")),
            " · ", upload.state === "accepted" ? t("Accepted", "បានទទួលយក") : t("Waiting for your review", "រង់ចាំការពិនិត្យ")));
    }));
}

function officerAction(item) {
  const post = (path, body) => run(async () => {
    await api("POST", `/commune/cases/${item.request_id}/${path}`, body);
    state.confirm = false;
  });
  const box = (...content) => h("div", { class: "actionbox next" }, h("h3", null, t("Next step", "ជំហានបន្ទាប់")), content);
  const button = (label, path, body, kind = "primary") =>
    h("button", { class: kind, "data-action": path, disabled: state.busy, onclick: () => post(path, body) }, label);

  switch (item.status) {
    case "received":
      return box(
        h("p", null, t("Make sure no certificate already exists for these children, in any commune.", "ពិនិត្យថាមិនទាន់មានសំបុត្រកំណើតនៅឃុំ ឬសង្កាត់ណាមួយ។")),
        button(t("Run duplicate check", "ពិនិត្យសំណើស្ទួន"), "duplicate-check"));
    case "checked":
      return box(
        h("p", null, t("FirstSteps gives you a 5-minute, one-use token. MOI releases only what the parent approved.", "FirstSteps ផ្តល់សិទ្ធិប្រើបានម្តង រយៈពេល ៥ នាទី។")),
        button(t("Fetch from MOI", "ទាញទិន្នន័យពី MOI"), "fetch"));
    case "missing":
      return box(h("p", null, t("Waiting for the parent to send the missing information.", "កំពុងរង់ចាំព័ត៌មាន ឬឯកសារពីឪពុកម្តាយ។")));
    case "review": {
      if (item.uploads.some((u) => u.state === "to_review") || Object.values(item.names || {}).some((n) => n.state === "to_review")) {
        return box(
          h("p", null, t("The parent sent what was missing. Check it, then decide.", "ឪពុកម្តាយបានផ្ញើព័ត៌មាន ឬឯកសារ។ សូមពិនិត្យមុនសម្រេច។")),
          h("div", { class: "chips" },
            button(t("Accept", "ទទួលយក"), "review", { accept: true }),
            button(t("Send back", "បញ្ជូនត្រឡប់"), "review", { accept: false }, "secondary")));
      }
      const issue = button(t("Issue certificate(s)", "ចេញសំបុត្រកំណើត"), "issue");
      issue.disabled = state.busy || !state.confirm;
      return box(
        h("label", { class: "check" },
          h("input", { type: "checkbox", id: "reviewed", checked: state.confirm, onchange: (e) => { state.confirm = e.target.checked; issue.disabled = !state.confirm; } }),
          t("I have reviewed the data and documents.", "ខ្ញុំបានពិនិត្យទិន្នន័យ និងឯកសារ។")),
        issue);
    }
    case "ready":
      return box(
        h("p", null, t("Ask the parent for pickup code ", "សូមសួរលេខកូដ "), h("b", null, item.pickup_code), t(" and check their ID.", " និងពិនិត្យអត្តសញ្ញាណ។")),
        button(t("Confirm collection", "បញ្ជាក់ការប្រគល់"), "collect"));
    case "rejected":
      return h("div", { class: "actionbox refused" }, h("h3", null, t("MOI released nothing", "MOI មិនបានផ្តល់ទិន្នន័យ")),
        h("p", null, t("The birth notice could not be verified for this parent.", "មិនអាចផ្ទៀងផ្ទាត់លិខិតជូនដំណឹងកំណើតបានទេ។")),
        h("p", null, t("Ask the parent to check the tracking number and send a new request.", "សូមឱ្យឪពុកម្តាយពិនិត្យលេខតាមដាន ហើយដាក់សំណើថ្មី។")));
    default:
      return null;
  }
}

function officerDetail(item) {
  const check = item.registry_check;
  const outcome = {
    clear: t("Clear · no earlier certificate or request", "គ្មានសំណើមុន"),
    issued: t("Certificate already issued", "បានចេញសំបុត្រកំណើតរួចហើយ"),
    pending: t("Earlier request in progress", "មានសំណើមុនកំពុងដំណើរការ"),
  };
  return [
    h("div", { class: "case-top" }, badge(item.status), sim(t("Mock commune system", "ប្រព័ន្ធឃុំគំរូ")),
      h("small", null, item.tracking_numbers.join(", "))),
    errorBox(),
    h("div", { class: item.data ? "case-grid" : "" },
      h("div", null,
        officerAction(item),
        item.certificates.length > 0 && h("section", { class: "panel certificates" },
          h("h3", null, t("Certificates issued", "សំបុត្រកំណើតដែលបានចេញ")),
          item.certificates.map((c) => h("p", null, h("b", null, c.certificate_no), " · ", c.tracking, c.child_name ? " · " + c.child_name : ""))),
        check && h("div", { class: "registry-box" },
          h("h3", null, icon("building"), t("Duplicate check, all communes", "ការពិនិត្យឆ្លងសង្កាត់"), source("commune")),
          check.results.map((r) => h("div", { class: "registry-result" },
            h("b", null, r.tracking),
            h("span", null, outcome[r.outcome], r.commune ? " · " + communeName(r.commune) : ""))))),
      releasedData(item)),
  ];
}

/* ------------------------------------------------------------ frame */

function page() {
  const [name, id] = state.route.split("/");
  if (name === "requests") return listPage();
  if (name === "guide") return [h("h1", null, t("Registration guide", "មគ្គុទ្ទេសក៍")), guide(true)];
  if (name === "new" && state.view === "parent") {
    return [
      h("button", { class: "back", onclick: () => go("overview") }, icon("back", 16), t("Overview", "ទិដ្ឋភាពទូទៅ")),
      newRequest(),
    ];
  }
  if (name === "case") {
    const item = state.items.find((i) => itemId(i) === id);
    if (item) {
      const officer = state.view === "officer";
      return [
        h("button", { class: "back", onclick: () => go("requests") }, icon("back", 16), officer ? t("Case queue", "បញ្ជីសំណើ") : t("My requests", "សំណើរបស់ខ្ញុំ")),
        h("div", { class: "eyeline" }, t("BIRTH CERTIFICATE REQUEST", "សំណើសំបុត្រកំណើត")),
        h("h1", null, item.reference),
        officer ? officerDetail(item) : [errorBox(), parentDetail(item)],
      ];
    }
  }
  return overview();
}

async function signOut() {
  await run(async () => {
    await api("POST", state.view === "officer" ? "/commune/logout" : "/api/auth/logout");
    state.parent = null;
    state.officer = null;
    state.items = [];
    state.nameDrafts = {};
    state.login = { persona: null, pin: "" };
    seenStatus = null;
    document.getElementById("push")?.remove();
  });
  go("overview");
}

function shell() {
  const officer = state.view === "officer";
  const name = officer ? t("Commune officer", "មន្ត្រីឃុំ ឬសង្កាត់") : t(state.parent.name, state.parent.kh);
  const current = state.route.split("/")[0];
  const nav = [
    ["overview", "home", t("Overview", "ទិដ្ឋភាពទូទៅ")],
    ["requests", "list", officer ? t("Case queue", "បញ្ជីសំណើ") : t("My requests", "សំណើរបស់ខ្ញុំ")],
    ["guide", "book", t("Registration guide", "មគ្គុទ្ទេសក៍")],
  ];
  const selected = (key) => current === key || (key === "requests" && ["case", "new"].includes(current));
  return h("div", { class: "shell" },
    state.menu && h("button", { class: "scrim", "aria-label": t("Close navigation", "បិទម៉ឺនុយ"), onclick: () => { state.menu = false; render(); } }),
    h("aside", { class: "sidebar " + (state.menu ? "open" : "") },
      h("div", null, brand(),
        h("div", { class: "navlabel" }, t("WORKSPACE", "កន្លែងធ្វើការ")),
        h("nav", null, nav.map(([key, symbol, label]) =>
          h("button", { class: selected(key) ? "navitem selected" : "navitem", onclick: () => go(key) },
            icon(symbol, 19), label,
            key === "requests" && h("span", { class: "count" }, String(state.items.length)))))),
      h("div", { class: "sidebottom" },
        !EMBEDDED && h("a", { class: "switcher", href: officer ? "portal.html" : "portal.html?view=officer" },
          icon(officer ? "user" : "building"),
          h("span", null, h("small", null, t("Demo", "សាកល្បង")), h("b", null, officer ? t("Open parent view", "ទិដ្ឋភាពឪពុកម្តាយ") : t("Open officer view", "ទិដ្ឋភាពមន្ត្រី")))),
        h("button", { class: "account", onclick: signOut },
          h("span", { class: "avatar" }, officer ? icon("building") : name.slice(0, 1)),
          h("span", null, h("b", null, name), h("small", null, t("Sign out", "ចាកចេញ"))),
          icon("out", 15)))),
    h("div", { class: "mainwrap" },
      h("header", { class: "topbar" },
        h("button", { class: "hamb iconbtn", "aria-label": t("Open navigation", "បើកម៉ឺនុយ"), onclick: () => { state.menu = !state.menu; render(); } }, icon("menu", 22)),
        h("div", { class: "crumb" }, h("b", null, officer ? t("Officer portal", "ផតថលមន្ត្រី") : t("Parent portal", "ផតថលឪពុកម្តាយ"))),
        h("div", { class: "topright" },
          h("span", { class: "demo-pill" }, h("i"), OFFLINE ? t("Offline demo", "ក្រៅបណ្តាញ") : t("Simulated", "សាកល្បង")),
          languageButton())),
      h("main", { class: "content" },
        officer && h("div", { class: "office-select" }, communeSelect((id) => run(async () => { await officerSignIn(id); go("requests"); }))),
        !["case", "new"].includes(current) && errorBox(),
        page(),
        h("footer", null,
          h("span", null, icon("feet", 14), " FirstSteps"),
          h("span", null, t("Demo with synthetic data", "ទិន្នន័យគំរូ"))))));
}

let shownItems = "";

function render() {
  if (!state.config) return;
  const focused = document.activeElement && document.activeElement.id;
  document.documentElement.lang = state.kh ? "km" : "en";
  document.body.classList.toggle("embedded", EMBEDDED);
  document.body.classList.toggle("officer-view", state.view === "officer");
  let screen;
  if (signedIn()) screen = shell();
  else screen = state.view === "officer" ? officerSignInScreen() : parentSignIn();
  root.replaceChildren(screen);
  shownItems = JSON.stringify(state.items);
  if (focused) {
    const el = document.getElementById(focused);
    if (el) el.focus({ preventScroll: true });
  }
}

/* Keep both screens up to date while the other side works. */
async function poll() {
  if (signedIn() && !state.busy && !document.hidden) {
    try {
      await loadItems();
      // Compare with what is on screen, so a change is never missed. The form is left alone.
      if (!state.busy && state.route.split("/")[0] !== "new" && JSON.stringify(state.items) !== shownItems) render();
    } catch (error) {
      if (error.code === "session_expired") { await signedOut(); render(); }
    }
  }
  setTimeout(poll, 1200);
}

async function start() {
  try {
    state.config = await api("GET", "/api/config");
    state.personas = await api("GET", "/api/demo/personas").catch(() => []);
    if (state.view === "officer") {
      state.officer = await api("GET", "/commune/me").catch(() => null);
      if (!state.officer && EMBEDDED) await officerSignIn(state.officerCommune);
      if (state.officer) state.officerCommune = state.officer.commune;
    } else {
      state.parent = await api("GET", "/api/me").catch(() => null);
    }
    await loadItems();
  } catch {
    root.replaceChildren(h("p", { role: "alert" }, "The service is unavailable. Check that the server is running, then reload."));
    return;
  }
  window.addEventListener("hashchange", onRoute);
  onRoute();
  poll();
}

start();
