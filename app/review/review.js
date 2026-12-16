const byId = id => document.getElementById(id);
const historySelect = byId("history");
const reviewForm = byId("review-form");
let ticket;
let investigation;

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) {
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (HTTP ${response.status}).`);
  }
  return body;
}

function dateLabel(value) {
  return value ? new Date(value).toLocaleString() : "";
}

function actionLabel(value) {
  return value ? value.replaceAll("_", " ") : "Unavailable";
}

function renderList(id, records, emptyLabel) {
  const target = byId(id);
  target.replaceChildren();
  for (const [label, detail] of records.length ? records : [[emptyLabel, ""]]) {
    const row = document.createElement("li");
    row.textContent = label;
    if (detail) {
      const note = document.createElement("small");
      note.textContent = detail;
      row.append(note);
    }
    target.append(row);
  }
}

function renderInvestigation() {
  byId("diagnosis").hidden = !investigation;
  reviewForm.hidden = !investigation || Boolean(investigation.review);
  reviewForm.reset();
  if (!investigation) {
    byId("review-state").textContent = "Select a saved investigation or run Groq to create one.";
    return;
  }
  const { diagnosis, review } = investigation;
  byId("finding").textContent = diagnosis.finding;
  byId("next-action").textContent = diagnosis.next_action ?? "No next step was recorded.";
  const details = byId("decision-details");
  details.open = false;
  const actions = byId("actions");
  actions.replaceChildren();
  const fields = [
    ["Model proposal", "proposed_action" in diagnosis ? actionLabel(diagnosis.proposed_action) : ""],
    ["Checked action", diagnosis.action ? actionLabel(diagnosis.action) : ""],
    ["Evidence check", diagnosis.action_check],
  ];
  for (const [label, value] of fields) {
    if (!value) continue;
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = label;
    detail.textContent = value;
    actions.append(term, detail);
  }
  details.hidden = !actions.childElementCount;
  renderList("citations", (diagnosis.evidence_ids ?? []).map(id => [id, ""]), "No citations recorded.");
  byId("runbook-title").textContent = diagnosis.runbook?.title ?? "Runbook";
  byId("guidance").textContent = diagnosis.runbook?.guidance.replaceAll("**", "") ?? "No runbook excerpt was saved.";
  byId("runbook-source").textContent = diagnosis.runbook?.source ?? "";
  byId("review-state").textContent = review
    ? `${{ approve: "Approved", reject: "Rejected", escalate: "Escalated" }[review.decision]} · ${dateLabel(review.reviewed_at)} — ${review.reason}`
    : "Review pending";
}

async function openInvestigation(id) {
  investigation = null;
  renderInvestigation();
  if (id) {
    const record = await api(`/investigations/${encodeURIComponent(id)}`);
    if (record.ticket_id !== ticket.ticket_id) throw new Error("This investigation belongs to another ticket.");
    investigation = record;
    historySelect.value = id;
  }
  renderInvestigation();
  const query = new URLSearchParams({ ticket: ticket.ticket_id });
  if (investigation) query.set("investigation", investigation.investigation_id);
  window.history.replaceState(null, "", `?${query}`);
}

async function loadHistory(preferredId) {
  const items = await api(`/tickets/${encodeURIComponent(ticket.ticket_id)}/investigations`);
  historySelect.replaceChildren();
  for (const item of items) {
    historySelect.add(new Option(
      `${dateLabel(item.created_at)} · ${item.decision ? actionLabel(item.decision) : "Review pending"} · ${item.investigation_id.slice(0, 8)}`,
      item.investigation_id
    ));
  }
  if (!items.length) historySelect.add(new Option("No saved investigations", ""));
  await openInvestigation(
    items.some(item => item.investigation_id === preferredId) ? preferredId : items[0]?.investigation_id
  );
}

async function openTicket(id, preferredId) {
  ticket = null;
  investigation = null;
  historySelect.replaceChildren();
  renderInvestigation();
  for (const field of ["subject", "complaint", "order", "payments", "logs"]) byId(field).replaceChildren();
  byId("ticket-label").textContent = id;
  ticket = await api(`/tickets/${encodeURIComponent(id)}`);
  byId("ticket-id").value = ticket.ticket_id;
  byId("subject").textContent = ticket.subject;
  byId("complaint").textContent = ticket.complaint;
  byId("order").textContent = ticket.order_id ?? "No linked order";
  renderList("payments", ticket.payments.map(row => [
    `${row.payment_id} · ${actionLabel(row.status)}`, dateLabel(row.event_at)
  ]), "No payment records.");
  renderList("logs", ticket.logs.map(row => [
    `${row.log_id} · ${actionLabel(row.event)}`, `${dateLabel(row.event_at)} · ${row.message}`
  ]), "No log records.");
  await loadHistory(preferredId);
}

async function perform(message, operation) {
  const notice = byId("notice");
  notice.className = "";
  notice.textContent = message;
  const controls = document.querySelectorAll("input, select, textarea, button");
  controls.forEach(control => { control.disabled = true; });
  try {
    await operation();
    notice.textContent = "";
  } catch (error) {
    notice.textContent = error.message;
    notice.className = "error";
  } finally {
    controls.forEach(control => { control.disabled = false; });
    byId("generate").disabled = !ticket;
    historySelect.disabled = !historySelect.value;
  }
}

byId("ticket-form").addEventListener("submit", event => {
  event.preventDefault();
  perform("Loading ticket…", () => openTicket(byId("ticket-id").value.trim()));
});
historySelect.addEventListener("change", () => {
  perform("Loading investigation…", () => openInvestigation(historySelect.value));
});
byId("generate").addEventListener("click", () => {
  perform("Generating and saving a Groq investigation…", async () => {
    const created = await api(`/tickets/${encodeURIComponent(ticket.ticket_id)}/investigations?provider=groq`, { method: "POST" });
    await loadHistory(created.investigation_id);
  });
});
reviewForm.addEventListener("submit", event => {
  event.preventDefault();
  const reason = byId("reason").value.trim();
  byId("reason").value = reason;
  if (!reviewForm.reportValidity()) return;
  const decision = byId("decision").value;
  perform("Saving review…", async () => {
    const id = investigation.investigation_id;
    await api(`/investigations/${id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, reason }),
    });
    await loadHistory(id);
  });
});

const query = new URLSearchParams(window.location.search);
perform("Loading ticket…", () => openTicket(query.get("ticket") || "TKT-00041", query.get("investigation")));
