/* Public web copy only (WEB is set by scripts/build-web.sh). The commune office is not part of
   FirstSteps, so on the website a simulated officer works each case in the background, pressing
   the same buttons as the officer screen, one step at a time. Same rules as demo.js. */
"use strict";

(() => {
  if (typeof WEB === "undefined" || !WEB) return;
  const STEP_MS = 1500;
  const RETRY_MS = 8000;
  const retryAt = new Map();  // case id -> time a failed step may be tried again
  let signedIn = false;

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
      if (!signedIn) {
        await MockApi.call("POST", "/commune/demo-login", { commune: "tonle-bassac" });
        signedIn = true;
      }
      const cases = (await MockApi.call("GET", "/commune/cases")).reverse();  // oldest first
      const due = cases.find((c) => nextStep(c) && (retryAt.get(c.request_id) || 0) <= Date.now());
      if (due) {
        const [action, body] = nextStep(due);
        try {
          await MockApi.call("POST", `/commune/cases/${due.request_id}/${action}`, body);
        } catch (error) {
          if (error.code === "session_expired") signedIn = false;
          else retryAt.set(due.request_id, Date.now() + RETRY_MS);
        }
      }
    } catch (error) {
      if (error.code === "session_expired") signedIn = false;
    }
    setTimeout(tick, STEP_MS);
  }
  tick();
})();
