/* OFFLINE BACKUP ONLY. Imitates the server inside the browser so the demo can
   still be shown if the server will not start. No network, no signatures, no
   security: the real checks are in the Python server. */
"use strict";

const MockApi = (() => {
  const KEY = "firststeps-offline-v2";
  // scripts/build-web.sh sets this to true in the public copy: each new tab starts fresh.
  const SESSION_ONLY = false;
  const store = () => (SESSION_ONLY ? sessionStorage : localStorage);
  const D = typeof OFFLINE_DATA === "undefined" ? null : OFFLINE_DATA;
  let memory = null;

  function load() {
    try {
      const saved = store().getItem(KEY);
      if (saved) return JSON.parse(saved);
    } catch { /* storage blocked: stay in memory */ }
    return memory || { parent: null, officer: null, cases: [], log: [], seq: 0 };
  }
  function save(state) {
    memory = state;
    try { store().setItem(KEY, JSON.stringify(state)); } catch { /* ignore */ }
  }
  const fail = (code) => { throw { code }; };
  const now = () => new Date().toISOString();
  const random = () => Math.random().toString(16).slice(2, 8).toUpperCase();
  const person = (ref) => D.personas.find((p) => p.ref === ref);

  function log(state, from, to, label, path, status = 200, reply = null) {
    const seq = ++state.seq;
    state.log.push({
      seq, end_seq: ++state.seq, sent_at: now(), at: now(), from, to, via: "simulated", label, method: "POST", path, status,
      ok: status < 300, sent: { note: "offline backup: no real call was made" }, received: reply,
    });
  }
  /* The release call, with MOI's decision on the tracking numbers shown inside it. */
  /* result: "released", "rejected" (wrong number) or "duplicate" (already requested). */
  function moiCall(state, from, result) {
    const status = { released: 200, rejected: 404, duplicate: 409 }[result];
    const code = { rejected: "notice_not_verified", duplicate: "already_requested" }[result];
    const call = {
      seq: ++state.seq, end_seq: null, sent_at: now(), at: now(), from, to: "moi", via: "simulated",
      label: "Ask MOI: check tracking number, then release data", method: "POST", path: "/moi/release",
      status, ok: status === 200, sent: { note: "offline backup: no real call was made" },
      received: code ? { code } : null,
    };
    state.log.push(call);
    const check = (label, path, s, received) => state.log.push({
      seq: ++state.seq, end_seq: ++state.seq, sent_at: now(), at: now(), from: "moi", to: "moi", via: "check",
      label, method: "CHECK", path, status: s, ok: s === 200, sent: null, received,
    });
    if (result === "rejected") {
      check("MOI: tracking number rejected. Nothing fetched, nothing sent", "birth notice names this parent", 404, { code });
    } else {
      check("MOI: tracking number verified", "birth notice names this parent", 200, { result: "verified" });
      if (result === "duplicate") {
        check("MOI: already requested for this child. Nothing fetched, nothing sent",
          "data not released before for this tracking number", 409, { code });
      }
    }
    call.end_seq = ++state.seq;
  }
  function move(c, status, code = status) {
    c.status = status;
    c.events.push({ code, at: now() });
  }
  const parentView = (c) => ({
    id: c.id, reference: c.reference, commune: c.commune, tracking_numbers: c.tracking_numbers,
    status: c.status, released: c.released, missing_items: c.missing_items, pickup_code: c.pickup_code,
    created_at: c.created_at, events: c.events,
    can_withdraw: !c.released && ["received", "acknowledged"].includes(c.status),
  });
  const officerView = (c) => ({
    request_id: c.id, reference: c.reference, commune: c.commune, tracking_numbers: c.tracking_numbers,
    status: c.status, created_at: c.created_at, data: c.data,
    gaps: c.gaps, uploads: c.uploads, names: c.names, certificates: c.certificates, pickup_code: c.pickup_code,
  });

  /* Same answers as the server gives, worked out in advance by make_offline_data.py. */
  function fromMoi(c) {
    const notices = c.tracking_numbers.map((n) => D.notices.find((x) => x.tracking === n));
    if (notices.some((n) => !n || ![n.parent_id, n.guardian_id].includes(c.parent_ref))) return null;
    const first = notices[0];
    const names = notices.flatMap((n) => n.gaps.filter((g) => g.code.startsWith("child_name:")));
    return {
      data: { ...first.data, children: notices.flatMap((n) => n.data.children || []) },
      gaps: [...names, ...first.gaps.filter((g) => !g.code.startsWith("child_name:"))],
    };
  }

  function officerAction(state, c, action, body) {
    const me = "commune:" + c.commune;
    const tell = (status) => log(state, me, "firststeps", "Status update: " + status, `/api/requests/${c.id}/status`, 204);
    if (action === "accept") {
      if (c.status !== "received") fail("out_of_date");
      tell("acknowledged");
      move(c, "acknowledged");
    } else if (action === "fetch") {
      if (c.status !== "acknowledged") fail("out_of_date");
      log(state, me, "firststeps", "Ask FirstSteps for a consent token", `/api/requests/${c.id}/consent-token`);
      const answer = fromMoi(c);
      if (!answer) {
        moiCall(state, me, "rejected");
        tell("rejected");
        move(c, "rejected");
        return;
      }
      state.released = state.released || [];
      if (c.tracking_numbers.some((n) => state.released.includes(n))) {
        moiCall(state, me, "duplicate");
        tell("duplicate");
        move(c, "duplicate");
        return;
      }
      state.released.push(...c.tracking_numbers);
      moiCall(state, me, "released");
      c.data = answer.data;
      c.gaps = answer.gaps;
      c.missing_items = answer.gaps.map((g) => g.code);
      c.released = true;
      const status = answer.gaps.length ? "missing" : "review";
      tell(status);
      move(c, status);
    } else if (action === "review") {
      const uploads = c.uploads.filter((u) => u.state === "to_review");
      const names = Object.values(c.names).filter((n) => n.state === "to_review");
      if (c.status !== "review" || !(uploads.length || names.length)) fail("out_of_date");
      [...uploads, ...names].forEach((u) => { u.state = body.accept ? "accepted" : "rejected"; });
      if (body.accept) c.events.push({ code: "accepted", at: now() });
      else { c.missing_items = [...uploads.map((u) => u.item), ...names.map((n) => "child_name:" + n.tracking)]; move(c, "missing"); }
      tell(body.accept ? "accepted" : "missing");
    } else if (action === "issue") {
      const accepted = new Set([...c.uploads.filter((u) => u.state === "accepted").map((u) => u.item),
        ...Object.values(c.names).filter((n) => n.state === "accepted").map((n) => "child_name:" + n.tracking)]);
      if (c.status !== "review" || c.gaps.some((g) => !accepted.has(g.code))) fail("review_needed");
      if (D.certificates.concat(state.cases.flatMap((x) => x.certificates)).some((x) => c.tracking_numbers.includes(x.tracking))) fail("already_issued");
      c.certificates = c.tracking_numbers.map((n) => ({ tracking: n, certificate_no: "SIM-BC-2026-" + random().slice(0, 4), commune: c.commune,
        child_name: c.names[n] ? c.names[n].surname + " " + c.names[n].given_name : c.data.children.find((x) => x.tracking === n).child_name }));
      c.pickup_code = random();
      tell("ready");
      move(c, "ready");
    } else if (action === "collect") {
      tell("collected");
      move(c, "collected");
    } else fail("not_found");
  }

  function handle(state, method, path, body) {
    const parts = path.split("/").filter(Boolean);
    if (path === "/api/config") return { communes: D.communes, demo: true, max_children: 4 };
    if (path === "/api/demo/personas") return D.personas;
    if (path === "/api/camdx-log") return state.log;
    if (path === "/api/auth/demo-login") state.parent = body.parent_ref;
    if (path === "/api/auth/demo-login" || path === "/api/me") {
      if (!state.parent) fail("session_expired");
      const p = person(state.parent);
      return { name: p.name, kh: p.kh, ref: p.ref, csrf_token: "offline" };
    }
    if (path === "/api/auth/logout") { state.parent = null; return null; }
    if (path === "/commune/demo-login") state.officer = body.commune;
    if (path === "/commune/demo-login" || path === "/commune/me") {
      if (!state.officer) fail("session_expired");
      return { commune: state.officer, csrf_token: "offline" };
    }
    if (path === "/commune/logout") { state.officer = null; return null; }

    if (parts[0] === "api" && parts[1] === "requests") {
      if (!state.parent) fail("session_expired");
      const mine = state.cases.filter((c) => c.parent_ref === state.parent);
      if (parts.length === 2 && method === "GET") return mine.slice().reverse().map(parentView);
      if (parts.length === 2) {
        if (mine.some((c) => c.commune === body.commune_id && ["received", "acknowledged", "review", "missing"].includes(c.status)
          && c.tracking_numbers.some((n) => body.tracking_numbers.includes(n)))) fail("already_open");
        const c = {
          id: random() + random(), reference: "FS-" + random(), parent_ref: state.parent, commune: body.commune_id,
          tracking_numbers: body.tracking_numbers, status: "received", released: false, missing_items: [], pickup_code: null,
          created_at: now(), events: [{ code: "received", at: now() }], data: null, gaps: [],
          uploads: [], names: {}, certificates: [], order: state.cases.length,
        };
        state.cases.push(c);
        log(state, "firststeps", "commune:" + c.commune, "New case", "/commune/cases", 202);
        return parentView(c);
      }
      const c = mine.find((x) => x.id === parts[2]);
      if (!c) fail("not_found");
      if (parts[3] === "withdraw") {
        move(c, "withdrawn");
        log(state, "firststeps", "commune:" + c.commune, "Approval withdrawn", `/commune/cases/${c.id}/withdrawn`, 204);
      }
      if (parts[3] === "uploads") {
        const item = body.get("item");
        if (c.status !== "missing" || item !== "marriage_certificate" || !c.missing_items.includes(item)) fail("out_of_date");
        c.uploads.push({ item, name: body.get("file").name, state: "to_review" });
        c.missing_items = c.missing_items.filter((m) => m !== item);
        move(c, c.missing_items.length ? "missing" : "review", "uploaded");
        log(state, "firststeps", "commune:" + c.commune, "Forward uploaded document", `/commune/cases/${c.id}/uploads`, 202);
      }
      if (parts[3] === "child-name") {
        const item = "child_name:" + body.tracking;
        if (c.status !== "missing" || !c.missing_items.includes(item)) fail("out_of_date");
        const clean = (v) => {
          const n = typeof v === "string" ? v.trim().normalize("NFC") : "";
          if (!n || [...n].length > 100 || !/\p{L}/u.test(n) || !/^[\p{L}\p{M} ’'\-។]+$/u.test(n)) fail("bad_child_name");
          return n;
        };
        c.names[body.tracking] = { tracking: body.tracking, surname: clean(body.surname), given_name: clean(body.given_name), state: "to_review" };
        c.missing_items = c.missing_items.filter((m) => m !== item);
        move(c, c.missing_items.length ? "missing" : "review", "name_submitted");
        log(state, "firststeps", "commune:" + c.commune, "Forward baby's name from parent", `/commune/cases/${c.id}/child-name`, 202);
      }
      return parentView(c);
    }

    if (parts[0] === "commune" && parts[1] === "cases") {
      if (!state.officer) fail("session_expired");
      const mine = state.cases.filter((c) => c.commune === state.officer);
      if (parts.length === 2) return mine.slice().reverse().map(officerView);
      const c = mine.find((x) => x.id === parts[2]);
      if (!c) fail("not_found");
      if (parts[3]) officerAction(state, c, parts[3], body);
      return officerView(c);
    }
    return fail("not_found");
  }

  return {
    async call(method, path, body) {
      if (!D) fail("service_error");
      const state = load();
      const result = handle(state, method, path, body);
      if (method !== "GET") save(state);
      return JSON.parse(JSON.stringify(result));
    },
    reset() {
      save({ parent: null, officer: null, cases: [], log: [], seq: 0 });
    },
  };
})();
