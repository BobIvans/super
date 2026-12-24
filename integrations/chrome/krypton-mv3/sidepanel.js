const HOST_NAME = "com.krypton.super_context";
const MAX_TEXT_CHARS = 20000;
const MAX_OUTBOX_ITEMS = 30;
const STORAGE_KEY = "kryptonSelectedContextOutbox";

const el = (id) => document.getElementById(id);
let currentRecord = null;

function setStatus(message) {
  el("connection").textContent = message;
}

function sanitizeUrl(raw) {
  try {
    const url = new URL(raw);
    if (url.protocol !== "http:" && url.protocol !== "https:") return "";
    url.username = "";
    url.password = "";
    url.search = "";
    url.hash = "";
    return url.toString();
  } catch {
    return "";
  }
}

async function sha256(text) {
  const bytes = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function activeTabCapture(mode) {
  const tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  const tab = tabs[0];
  if (!tab || typeof tab.id !== "number") throw new Error("No active tab is available.");
  const results = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    args: [mode, MAX_TEXT_CHARS],
    func: (captureMode, limit) => {
      const selected = String(window.getSelection?.() ?? "").trim();
      const visible = String(document.body?.innerText ?? "").trim();
      const content = captureMode === "selection" ? selected : visible;
      return {
        title: String(document.title ?? "").slice(0, 300),
        url: String(location.href ?? ""),
        text: content.slice(0, limit),
        truncated: content.length > limit,
      };
    },
  });
  const result = results?.[0]?.result;
  if (!result || !result.text) throw new Error("The requested selection/page text is empty.");
  const text = String(result.text).slice(0, MAX_TEXT_CHARS);
  currentRecord = {
    localId: crypto.randomUUID(),
    capturedAt: new Date().toISOString(),
    title: String(result.title || "Selected browser context").slice(0, 300),
    url: sanitizeUrl(result.url),
    text,
    truncated: result.truncated === true,
    sourceKind: mode === "selection" ? "BROWSER_SELECTION" : "ACTIVE_TAB_VISIBLE_TEXT",
    contentSha256: await sha256(text),
    localStatus: "PREVIEW_ONLY_NOT_PERSISTED",
  };
  el("page-title").value = currentRecord.title;
  el("page-url").value = currentRecord.url;
  el("source-text").value = currentRecord.text;
  el("capture-meta").textContent =
    "Captured " + currentRecord.text.length + " chars · SHA-256 " + currentRecord.contentSha256.slice(0, 16) +
    (currentRecord.truncated ? " · truncated at 20,000 chars" : "") +
    " · preview only · not saved until you prepare a proposal or export";
  el("proposal-output").textContent = "Preview ready. Nothing has been saved yet. Prepare a TaskProposal or export after redacting.";
  el("decision-status").textContent = "No decision recorded.";
}

async function saveOutbox(record) {
  const stored = await chrome.storage.local.get({ [STORAGE_KEY]: [] });
  const list = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
  const next = [...list.filter((item) => item.localId !== record.localId), record].slice(-MAX_OUTBOX_ITEMS);
  await chrome.storage.local.set({ [STORAGE_KEY]: next });
}

async function updateCurrentRecord(patch) {
  if (!currentRecord) throw new Error("Capture context before preparing a proposal.");
  currentRecord = { ...currentRecord, ...patch, localStatus: "SAVED_AFTER_USER_ACTION", updatedAt: new Date().toISOString() };
  await saveOutbox(currentRecord);
}

async function prepareProposal() {
  if (!currentRecord) throw new Error("Capture selected text or visible page text first.");
  const action = el("action-kind").value;
  const annotation = el("annotation").value.trim();
  const content = el("source-text").value;
  if (!annotation) throw new Error("Add an instruction before preparing the proposal.");
  if (!content.trim()) throw new Error("The edited preview is empty.");
  if (content.length > MAX_TEXT_CHARS || new TextEncoder().encode(content).length > 80_000) {
    throw new Error("Edited preview exceeds the local context size limit.");
  }
  const originalContent = currentRecord.text;
  await updateCurrentRecord({
    text: content,
    contentSha256: await sha256(content),
    contentEdited: content !== originalContent,
  });
  const message = {
    type: "CAPTURE_AND_PROPOSE",
    content,
    title: currentRecord.title,
    sourceUrl: currentRecord.url,
    captureMode: currentRecord.sourceKind === "BROWSER_SELECTION" ? "selection" : "visible",
    action,
    annotation,
    targetAgent: "general",
    outputLanguage: "en",
  };
  el("proposal-output").textContent = "Contacting local Native Messaging host…";
  try {
    const response = await chrome.runtime.sendNativeMessage(HOST_NAME, message);
    if (!response || response.status !== "PROPOSAL_ONLY" || !response.taskProposal) {
      throw new Error(response?.error || "Native host returned an invalid response.");
    }
    setStatus("Native host: CONNECTED FOR LOCAL PROPOSALS");
    await updateCurrentRecord({
      taskProposal: response.taskProposal,
      proposalStatus: "PROPOSAL_ONLY_NOT_DISPATCHED",
      annotation,
      requestedAction: action,
    });
    el("proposal-output").textContent = JSON.stringify({
      status: response.status,
      contextCard: response.contextCard,
      taskProposal: response.taskProposal,
      executionAuthority: "NONE",
    }, null, 2);
    el("decision-status").textContent = "Proposal prepared. YES / EDIT / NO below records a local decision only.";
  } catch (error) {
    setStatus("Native host: NOT CONNECTED");
    const errorText = String(error?.message || error);
    await updateCurrentRecord({
      requestedAction: action,
      annotation,
      proposalStatus: "BLOCKED_NATIVE_HOST_NOT_CONNECTED",
      lastError: errorText.slice(0, 500),
    });
    el("proposal-output").textContent =
      "Native host not installed or not reachable. The selected context remains saved locally; no command or worker was run.\n\n" +
      errorText;
  }
}

async function recordDecision(choice) {
  if (!currentRecord) throw new Error("Capture context first.");
  if (!currentRecord.taskProposal) throw new Error("A local TaskProposal is required before recording YES / EDIT / NO.");
  const status = {
    YES: "OWNER_YES_RECORDED_WAITING_FOR_MINIATURE",
    EDIT: "EDIT_REQUIRED_REBUILD_PROPOSAL",
    NO: "REJECTED_LOCALLY",
  }[choice];
  await updateCurrentRecord({
    ownerDecision: choice,
    ownerDecisionAt: new Date().toISOString(),
    decisionStatus: status,
    dispatchAuthority: "NONE",
  });
  el("decision-status").textContent =
    choice + " recorded locally · " + status + " · Miniature grant not issued · no execution";
}

async function exportContext() {
  if (!currentRecord) throw new Error("Capture context before exporting.");
  const content = el("source-text").value;
  if (!content.trim()) throw new Error("The edited preview is empty.");
  if (content.length > MAX_TEXT_CHARS || new TextEncoder().encode(content).length > 80_000) {
    throw new Error("Edited preview exceeds the local context size limit.");
  }
  await updateCurrentRecord({
    text: content,
    contentSha256: await sha256(content),
    contentEdited: content !== currentRecord.text,
  });
  const blob = new Blob([JSON.stringify(currentRecord, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "krypton-context-" + currentRecord.localId + ".json";
  anchor.click();
  URL.revokeObjectURL(url);
}

async function clearOutbox() {
  await chrome.storage.local.remove(STORAGE_KEY);
  currentRecord = null;
  el("page-title").value = "";
  el("page-url").value = "";
  el("source-text").value = "";
  el("capture-meta").textContent = "Local outbox cleared.";
  el("proposal-output").textContent = "No proposal yet.";
  el("decision-status").textContent = "No decision recorded.";
}

async function init() {
  setStatus("Native host: NOT CONNECTED");
  const stored = await chrome.storage.local.get({ [STORAGE_KEY]: [] });
  const list = Array.isArray(stored[STORAGE_KEY]) ? stored[STORAGE_KEY] : [];
  currentRecord = list[list.length - 1] ?? null;
  if (currentRecord) {
    el("page-title").value = currentRecord.title || "";
    el("page-url").value = currentRecord.url || "";
    el("source-text").value = currentRecord.text || "";
    el("capture-meta").textContent = "Restored local outbox item · " + (currentRecord.capturedAt || "");
    if (currentRecord.taskProposal) {
      el("proposal-output").textContent = JSON.stringify(currentRecord.taskProposal, null, 2);
      el("decision-status").textContent = currentRecord.decisionStatus || "Proposal restored. Awaiting local decision.";
    }
  }
}

el("capture-selection").addEventListener("click", () => activeTabCapture("selection").catch((e) => {
  el("capture-meta").textContent = String(e.message || e);
}));
el("capture-page").addEventListener("click", () => activeTabCapture("visible").catch((e) => {
  el("capture-meta").textContent = String(e.message || e);
}));
el("prepare-proposal").addEventListener("click", () => prepareProposal().catch((e) => {
  el("proposal-output").textContent = String(e.message || e);
}));
el("decision-yes").addEventListener("click", () => recordDecision("YES").catch((e) => {
  el("decision-status").textContent = String(e.message || e);
}));
el("decision-edit").addEventListener("click", () => recordDecision("EDIT").catch((e) => {
  el("decision-status").textContent = String(e.message || e);
}));
el("decision-no").addEventListener("click", () => recordDecision("NO").catch((e) => {
  el("decision-status").textContent = String(e.message || e);
}));
el("export-context").addEventListener("click", () => exportContext().catch((e) => {
  el("decision-status").textContent = String(e.message || e);
}));
el("clear-context").addEventListener("click", () => clearOutbox().catch((e) => {
  el("decision-status").textContent = String(e.message || e);
}));

init().catch((error) => {
  setStatus("Native host: NOT CONNECTED");
  el("capture-meta").textContent = "Extension storage could not be initialized: " + String(error.message || error);
});
