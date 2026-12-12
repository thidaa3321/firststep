/* The demo screen: the parent's phone and the exchange log. The commune officer's steps run
   automatically in the background (simulated officer, see below). */
"use strict";

const OFFLINE = location.protocol === "file:" || new URLSearchParams(location.search).get("offline") === "1";
const frames = {
  parent: document.getElementById("parent"),
};
const lines = document.getElementById("lines");
const detail = document.getElementById("detail");

if (OFFLINE) {
  document.getElementById("logkind").textContent = "OFFLINE BACKUP · simulated in the browser · no server, no signatures";
}

function openFrames() {
  const extra = OFFLINE ? "&offline=1" : "";
  for (const [view, frame] of Object.entries(frames)) {
    frame.src = `portal.html?view=${view}&embed=1${extra}&run=${Date.now()}`;
  }
}

const COMMUNES = { "tonle-bassac": "Tonle Bassac", bkk1: "BKK 1", bkk2: "BKK 2", bkk3: "BKK 3" };
function name(member) {
  if (member === "firststeps") return "FirstSteps";
  if (member === "moi") return "MOI service";
  if (member === "moi-registry") return "MOI registry";
  return "Commune " + (COMMUNES[member.split(":")[1]] || "");
}

/* Every call between institutions goes through CamDX. The line always says "CamDX"; the detail
   panel says which one: ours (simulated) or the organisers' sandbox. */
const camdxName = () => "CamDX";

function route(e) {
  const span = document.createElement("span");
  span.className = "route";
  const camdx = document.createElement("b");
  camdx.className = "camdx";
  camdx.textContent = camdxName(e);
  span.append(name(e.from) + " → ", camdx, " → " + name(e.to));
  return span;
}

let selected = null;
let shown = "";

function draw(entries) {
  const key = entries.map((e) => e.seq).join(",") + "|" + selected;
  if (key === shown) return;
  shown = key;
  if (!entries.length) {
    const li = document.createElement("li");
    li.className = "none";
    li.textContent = "No calls yet.";
    lines.replaceChildren(li);
    detail.textContent = "Click a line to see the masked token and reply.";
    return;
  }
  lines.replaceChildren(...[...entries].reverse().map((e) => {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = (e.ok ? "ok" : "refused") + (e.seq === selected ? " selected" : "");
    const parts = [
      ["time", new Date(e.at).toLocaleTimeString("en-GB")],
      ["route", null],
      ["label", e.label],
      ["code", e.ok ? `${e.status} OK` : `${e.status} REFUSED`],
    ];
    for (const [cls, text] of parts) {
      if (cls === "route") { button.appendChild(route(e)); continue; }
      const span = document.createElement("span");
      span.className = cls;
      span.textContent = text;
      button.appendChild(span);
    }
    button.addEventListener("click", () => { selected = e.seq; draw(entries); show(e); });
    li.appendChild(button);
    return li;
  }));
}

function show(e) {
  detail.textContent =
    `ROUTE  ${name(e.from)} → ${camdxName(e)}${e.via === "sandbox" ? " (organisers' sandbox)" : " (simulated)"} → ${name(e.to)}\n\n` +
    `${e.method} ${e.path}\n` + (e.via === "sandbox" ? "Authorization: Bearer •••" : `X-Road-Client: ${e.from}`) +
    `\n\nSENT\n${JSON.stringify(e.sent, null, 2)}` +
    `\n\nREPLY ${e.status}\n${JSON.stringify(e.received, null, 2)}`;
}

async function readLog() {
  if (OFFLINE) return MockApi.call("GET", "/api/camdx-log");
  const response = await fetch("/api/camdx-log", { cache: "no-store" });
  return response.ok ? response.json() : [];
}

async function poll() {
  try { draw(await readLog()); } catch { /* server restarting */ }
  setTimeout(poll, 1000);
}

document.getElementById("reset").addEventListener("click", async () => {
  if (OFFLINE) MockApi.reset();
  else await fetch("/api/demo/reset", { method: "POST", headers: { "X-Requested-With": "firststeps" } });
  selected = null;
  shown = "";
  officer.csrf = null;
  retryAt.clear();
  openFrames();
});

/* ------------------------------------------------------------ simulated commune officer

   The commune's system is not ours, so nothing in it changes. This stands in for the officer:
   it signs in to the commune mock and presses the same buttons the officer screen has, by
   calling the commune's own officer API, one step at a time. */
const STEP_MS = 1500;
const RETRY_MS = 8000;
const officer = { csrf: null };
const retryAt = new Map();  // case id -> time a failed step may be tried again
const officerStatus = document.getElementById("officer-status");

async function commune(method, path, body) {
  if (OFFLINE) return MockApi.call(method, path, body);
  const headers = { Accept: "application/json", "X-Requested-With": "firststeps" };
  if (method !== "GET" && officer.csrf) headers["X-CSRF-Token"] = officer.csrf;
  if (body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, {
    method, headers, credentials: "same-origin", cache: "no-store",
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw { code: data.code || "service_error" };
  }
  return response.status === 204 ? null : response.json();
}

/* What the officer does next with a case, or null to wait for the parent (or nothing left). */
function nextStep(c) {
  if (c.status === "received") return ["duplicate-check"];
  if (c.status === "checked") return ["fetch"];
  if (c.status === "review") {
    const sent = c.uploads.some((u) => u.state === "to_review")
      || Object.values(c.names || {}).some((n) => n.state === "to_review");
    return sent ? ["review", { accept: true }] : ["issue"];
  }
  return null;
}

const STEP_LABEL = {
  "duplicate-check": "checking for an earlier certificate",
  fetch: "asking MOI for the approved data",
  review: "accepting what the parent sent",
  issue: "issuing the certificate(s)",
};

function showOfficer(text, error = false) {
  officerStatus.textContent = text;
  officerStatus.classList.toggle("error", error);
}

async function officerTick() {
  try {
    if (!officer.csrf) {
      officer.csrf = (await commune("POST", "/commune/demo-login", { commune: "tonle-bassac" })).csrf_token;
    }
    const cases = (await commune("GET", "/commune/cases")).reverse();  // oldest first
    const due = cases.find((c) => nextStep(c) && (retryAt.get(c.request_id) || 0) <= Date.now());
    if (due) {
      const [action, body] = nextStep(due);
      showOfficer(`Commune (simulated officer): ${STEP_LABEL[action]}…`);
      try {
        await commune("POST", `/commune/cases/${due.request_id}/${action}`, body);
        showOfficer("");
      } catch (error) {
        if (error.code === "session_expired") officer.csrf = null;
        else {
          retryAt.set(due.request_id, Date.now() + RETRY_MS);
          showOfficer(`Commune step failed (${error.code}). Trying again shortly.`, true);
        }
      }
    }
  } catch (error) {
    if (error.code === "session_expired") officer.csrf = null;
    else showOfficer(`Commune not reachable (${error.code || "service_error"}).`, true);
  }
  setTimeout(officerTick, STEP_MS);
}

openFrames();
poll();
officerTick();
