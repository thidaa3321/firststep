/* Public web copy only (WEB is set by scripts/build-web.sh). The commune office is not part of
   FirstSteps, so on the website a simulated officer works each case in the background, pressing
   the same buttons as the officer screen, one step at a time. Same rules as demo.js. */
"use strict";

(() => {
  if (typeof WEB === "undefined" || !WEB) return;
  const STEP_MS = 1500;
  const RETRY_MS = 8000;
  const retryAt = new Map();  // case id -> time a failed step may be tried again
  let communes = null;  // every commune office; each one works its own cases

  function nextStep(c) {
    if (c.status === "received") return ["accept"];
    if (c.status === "acknowledged") return ["fetch"];
    if (c.status === "review") {
      const sent = c.uploads.some((u) => u.state === "to_review")
        || Object.values(c.names || {}).some((n) => n.state === "to_review");
      return sent ? ["review", { accept: true }] : ["issue"];
    }
    return null;
  }

  async function tick() {
    try {
      if (!communes) communes = (await MockApi.call("GET", "/api/config")).communes.map((c) => c.id);
      for (const commune of communes) {  // one step per tick, at the first office with work
        await MockApi.call("POST", "/commune/demo-login", { commune });
        const cases = (await MockApi.call("GET", "/commune/cases")).reverse();  // oldest first
        const due = cases.find((c) => nextStep(c) && (retryAt.get(c.request_id) || 0) <= Date.now());
        if (!due) continue;
        const [action, body] = nextStep(due);
        try {
          await MockApi.call("POST", `/commune/cases/${due.request_id}/${action}`, body);
        } catch {
          retryAt.set(due.request_id, Date.now() + RETRY_MS);
        }
        break;
      }
    } catch { /* try again next tick */ }
    setTimeout(tick, STEP_MS);
  }
  tick();
})();
