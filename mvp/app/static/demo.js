/* The split screen: parent, officer, and the exchange log. */
"use strict";

const OFFLINE = location.protocol === "file:" || new URLSearchParams(location.search).get("offline") === "1";
const frames = {
  parent: document.getElementById("parent"),
  officer: document.getElementById("officer"),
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
  if (member === "moi") return "MOI";
  if (member === "camdx-sandbox") return "CamDX sandbox (organisers)";
  return "Commune " + (COMMUNES[member.split(":")[1]] || "");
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
      ["route", `${name(e.from)} → ${name(e.to)}`],
      ["label", e.label],
      ["code", e.ok ? `${e.status} OK` : `${e.status} REFUSED`],
    ];
    for (const [cls, text] of parts) {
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
    `${e.method} ${e.path}\nX-Road-Client: ${e.from}\n\nSENT\n${JSON.stringify(e.sent, null, 2)}` +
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
  openFrames();
});

openFrames();
poll();
