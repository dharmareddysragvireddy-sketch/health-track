"use strict";

const TIMEOUT_MS = 10000;
const PATIENT_ID_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;

const $ = (id) => document.getElementById(id);

let currentPatient = "";
let latestLoad = 0; // lets us ignore replies that arrive too late

class ApiError extends Error {
  // unconfirmed: we do not know whether the server acted on the request.
  constructor(message, { details = {}, unconfirmed = false } = {}) {
    super(message);
    this.details = details;
    this.unconfirmed = unconfirmed;
  }
}

// Every request goes through here, so all failures are handled in one place.
async function api(url, options = {}) {
  let response;
  try {
    response = await fetch(url, { ...options, signal: AbortSignal.timeout(TIMEOUT_MS) });
  } catch {
    throw new ApiError("Could not reach the server. Check your connection.", { unconfirmed: true });
  }

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const message = body?.error ?? `The server returned an error (${response.status}).`;
    throw new ApiError(message, { details: body?.details });
  }
  if (body === null) {
    throw new ApiError("The server sent an unreadable reply.", { unconfirmed: true });
  }
  return body;
}

const logsUrl = (patient) => `/api/patients/${encodeURIComponent(patient)}/logs`;

function show(id, text, kind = "") {
  $(id).textContent = text;
  $(id).className = `message ${kind}`;
}

function clearFormMessages() {
  show("description-error", "", "error");
  show("severity-error", "", "error");
  show("form-status", "");
}

function formatTime(timestamp) {
  // Trim microseconds to milliseconds, which every browser can parse.
  return new Date(timestamp.replace(/(\.\d{3})\d+Z$/, "$1Z")).toLocaleString();
}

function renderRows(logs) {
  const rows = logs.map((log) => {
    const row = document.createElement("tr");
    for (const value of [formatTime(log.logged_at), log.description, log.severity]) {
      // textContent, never innerHTML: typed text cannot run as code.
      row.insertCell().textContent = value;
    }
    return row;
  });
  $("log-rows").replaceChildren(...rows); // API order: newest is at the bottom
  show("table-status", logs.length ? "" : "No entries yet.");
}

async function loadLogs(thisLoad) {
  show("table-status", "Loading...");
  try {
    const data = await api(logsUrl(currentPatient));
    if (thisLoad === latestLoad) renderRows(data.logs);
  } catch (error) {
    if (thisLoad === latestLoad) {
      show("table-status", `${error.message} The table may be out of date. Press Reload to retry.`, "error");
    }
  }
}

let trendDays = [];

function clearTrend() {
  trendDays = [];
  for (const id of ["trend-chart", "trend-rows"]) $(id).replaceChildren();
  for (const id of ["trend-summary", "trend-status", "trend-readout"]) show(id, "");
}

function renderTrend(data) {
  clearTrend();
  if (!data.count) {
    show("trend-status", "No entries in the last 30 days.");
    return;
  }
  trendDays = data.days;
  show("trend-summary", `Overall average ${data.average_severity} from ${data.count} ${data.count === 1 ? "entry" : "entries"}. Gaps are days with no entries.`);
  drawTrend($("trend-chart"), $("trend-readout"), trendDays);

  for (const day of data.days.filter((d) => d.count)) {
    const row = $("trend-rows").insertRow();
    for (const value of [formatDay(day.date), day.average_severity, day.count]) {
      row.insertCell().textContent = value;
    }
  }
}

async function loadTrend(thisLoad) {
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  try {
    const url = `/api/patients/${encodeURIComponent(currentPatient)}/trend`;
    const data = await api(`${url}?tz=${encodeURIComponent(timezone)}`);
    if (thisLoad === latestLoad) renderTrend(data);
  } catch (error) {
    if (thisLoad === latestLoad) {
      show("trend-status", `${error.message} The chart may be out of date.`, "error");
    }
  }
}

// The table and chart load separately, so one failing does not hide the other.
function refresh() {
  const thisLoad = ++latestLoad;
  return Promise.all([loadLogs(thisLoad), loadTrend(thisLoad)]);
}

window.addEventListener("resize", () => {
  if (trendDays.length) drawTrend($("trend-chart"), $("trend-readout"), trendDays);
});

function closeRecords() {
  currentPatient = "";
  latestLoad++;
  $("records").hidden = true;
  $("entry-form").reset(); // never carry one patient's text over to another
  $("log-rows").replaceChildren();
  clearFormMessages();
  clearTrend();
}

// Editing the ID hides the old records, so nothing is saved to the wrong patient.
$("patient-id").addEventListener("input", closeRecords);

$("patient-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const patient = $("patient-id").value.trim();
  closeRecords();
  if (!PATIENT_ID_PATTERN.test(patient)) {
    show("patient-error", "Enter 1-64 letters, digits, hyphens or underscores.", "error");
    return;
  }
  show("patient-error", "", "error");
  currentPatient = patient;
  $("table-title").textContent = `Entries for ${patient}`;
  $("records").hidden = false;
  refresh();
});

$("reload-button").addEventListener("click", refresh);

function setSaving(saving) {
  // Blocks double submits and switching patient in the middle of a save.
  for (const id of ["save-button", "open-button", "patient-id"]) $(id).disabled = saving;
  $("save-button").textContent = saving ? "Saving..." : "Save entry";
}

$("entry-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  clearFormMessages();
  setSaving(true);

  const severity = $("severity").value;
  try {
    await api(logsUrl(currentPatient), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      // The server does the validation, so the rules live in one place.
      body: JSON.stringify({
        description: $("description").value,
        severity: severity === "" ? null : Number(severity),
      }),
    });
  } catch (error) {
    // The form is left as it is, so nothing the patient typed is lost.
    for (const [field, message] of Object.entries(error.details ?? {})) {
      show(`${field}-error`, message, "error");
    }
    const advice = error.unconfirmed
      ? "We could not confirm your entry was saved. Press Reload and check the table before trying again."
      : "Your entry was not saved.";
    show("form-status", `${error.message} ${advice}`, "error");
    return;
  } finally {
    setSaving(false);
  }

  $("entry-form").reset();
  show("form-status", "Entry saved.", "success");
  await refresh();
});
