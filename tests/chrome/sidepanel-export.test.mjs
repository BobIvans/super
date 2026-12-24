import assert from "node:assert/strict";
import { createHash, webcrypto } from "node:crypto";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import vm from "node:vm";

const SCRIPT = new URL("../../integrations/chrome/krypton-mv3/sidepanel.js", import.meta.url);
const STORAGE_KEY = "kryptonSelectedContextOutbox";

function sha256(value) {
  return createHash("sha256").update(value, "utf8").digest("hex");
}

async function loadPanel(sourceText, captureResult = null) {
  const original = "private selected context";
  const record = {
    localId: "ctx-test-1",
    capturedAt: "2026-12-23T00:00:00.000Z",
    title: "Test context",
    url: "https://example.test/docs",
    text: original,
    truncated: false,
    sourceKind: "BROWSER_SELECTION",
    contentSha256: sha256(original),
    localStatus: "CAPTURED_LOCAL_ONLY",
  };
  const storage = captureResult ? {} : { [STORAGE_KEY]: [record] };
  const elements = new Map();
  const blobs = [];
  let clickedAnchor = null;
  let resolveWrite;
  const writePromise = new Promise((resolve) => { resolveWrite = resolve; });

  function element(id) {
    if (!elements.has(id)) {
      elements.set(id, {
        value: "",
        textContent: "",
        handlers: {},
        addEventListener(type, handler) { this.handlers[type] = handler; },
      });
    }
    return elements.get(id);
  }

  class CapturedBlob {
    constructor(parts, options) {
      this.parts = parts;
      this.type = options?.type;
      blobs.push(this);
    }
  }

  class MockURL extends URL {
    static createObjectURL() { return "blob:krypton-test"; }
    static revokeObjectURL() {}
  }

  const document = {
    getElementById: element,
    createElement(tag) {
      assert.equal(tag, "a");
      const anchor = { href: "", download: "", click() { clickedAnchor = this; } };
      return anchor;
    },
  };
  const chrome = {
    tabs: {
      async query() { return [{ id: 1 }]; },
    },
    scripting: {
      async executeScript() { return [{ result: captureResult }]; },
    },
    storage: {
      local: {
        async get(defaults) { return { ...defaults, ...storage }; },
        async set(update) { Object.assign(storage, update); resolveWrite(); },
        async remove(key) { delete storage[key]; },
      },
    },
  };
  const context = {
    chrome,
    document,
    URL: MockURL,
    Blob: CapturedBlob,
    TextEncoder,
    Uint8Array,
    crypto: { subtle: webcrypto.subtle, randomUUID: () => "ctx-capture-test" },
    Date,
    JSON,
    String,
    Error,
  };
  vm.runInNewContext(await readFile(SCRIPT, "utf8"), context, { filename: "sidepanel.js" });
  await new Promise((resolve) => setImmediate(resolve));
  if (sourceText !== undefined) element("source-text").value = sourceText;
  return { element, storage, blobs, writePromise, get clickedAnchor() { return clickedAnchor; } };
}


async function captureContext(url) {
  const panel = await loadPanel(undefined, {
    title: "Example page",
    url,
    text: "selected context",
    truncated: false,
  });
  await panel.element("capture-selection").handlers.click();
  await new Promise((resolve) => setImmediate(resolve));
  return panel;
}

test("capture strips credentials, query strings and fragments from HTTPS provenance", async () => {
  const panel = await captureContext("https://user:pass@example.test/docs?token=secret#section");
  assert.equal(panel.storage[STORAGE_KEY], undefined);
  assert.equal(panel.element("page-url").value, "https://example.test/docs");
  assert.equal(panel.element("source-text").value, "selected context");
  assert.match(panel.element("capture-meta").textContent, /preview only.*not saved/i);
});

test("capture omits non-HTTP(S) URL schemes from provenance", async () => {
  for (const url of ["javascript:alert(1)", "data:text/html,private"]) {
    const panel = await captureContext(url);
    assert.equal(panel.storage[STORAGE_KEY], undefined);
    assert.equal(panel.element("page-url").value, "");
  }
});


test("capture stays in memory until export and persists only the redacted preview", async () => {
  const panel = await captureContext("https://example.test/docs");
  assert.equal(panel.storage[STORAGE_KEY], undefined);

  const edited = "redacted selected context";
  panel.element("source-text").value = edited;
  panel.element("export-context").handlers.click();
  await panel.writePromise;
  await new Promise((resolve) => setImmediate(resolve));

  const saved = panel.storage[STORAGE_KEY][0];
  assert.equal(saved.text, edited);
  assert.equal(saved.localStatus, "SAVED_AFTER_USER_ACTION");
  assert.equal(saved.contentSha256, sha256(edited));
  assert.notEqual(saved.text, "selected context");
  const exported = JSON.parse(panel.blobs[0].parts.join(""));
  assert.equal(exported.text, edited);
  assert.equal(exported.contentSha256, sha256(edited));
});

test("export serializes the edited preview and its matching digest", async () => {
  const edited = "redacted replacement text";
  const panel = await loadPanel(edited);
  panel.element("export-context").handlers.click();
  await panel.writePromise;
  await new Promise((resolve) => setImmediate(resolve));

  const saved = panel.storage[STORAGE_KEY][0];
  assert.equal(saved.text, edited);
  assert.equal(saved.contentSha256, sha256(edited));
  assert.equal(saved.contentEdited, true);
  assert.equal(panel.blobs.length, 1);
  assert.equal(panel.blobs[0].type, "application/json");
  const exported = JSON.parse(panel.blobs[0].parts.join(""));
  assert.equal(exported.text, edited);
  assert.equal(exported.contentSha256, sha256(edited));
  assert.equal(panel.clickedAnchor.download, "krypton-context-ctx-test-1.json");
});

test("export rejects an empty edited preview without creating a download", async () => {
  const panel = await loadPanel("   ");
  panel.element("export-context").handlers.click();
  await new Promise((resolve) => setImmediate(resolve));

  assert.equal(panel.blobs.length, 0);
  assert.equal(panel.clickedAnchor, null);
  assert.match(panel.element("decision-status").textContent, /edited preview is empty/i);
});


test("proposal preparation persists only the redacted preview when the native host is unavailable", async () => {
  const panel = await captureContext("https://example.test/docs");
  const edited = "redacted proposal context";
  panel.element("source-text").value = edited;
  panel.element("annotation").value = "Prepare a local proposal only";
  panel.element("action-kind").value = "APP_BUILDER";

  await panel.element("prepare-proposal").handlers.click();

  const saved = panel.storage[STORAGE_KEY][0];
  assert.equal(saved.text, edited);
  assert.equal(saved.contentSha256, sha256(edited));
  assert.equal(saved.localStatus, "SAVED_AFTER_USER_ACTION");
  assert.equal(saved.proposalStatus, "BLOCKED_NATIVE_HOST_NOT_CONNECTED");
  assert.equal(saved.annotation, "Prepare a local proposal only");
  assert.equal(saved.requestedAction, "APP_BUILDER");
  assert.equal(saved.taskProposal, undefined);
  assert.notEqual(saved.text, "selected context");
  assert.match(panel.element("proposal-output").textContent, /Native host not installed or not reachable/i);
});


test("manifest remains least-privilege for selected-context capture", async () => {
  const manifestUrl = new URL("../../integrations/chrome/krypton-mv3/manifest.json", import.meta.url);
  const manifest = JSON.parse(await readFile(manifestUrl, "utf8"));
  assert.equal(manifest.manifest_version, 3);
  assert.deepEqual([...manifest.permissions].sort(), [
    "activeTab", "nativeMessaging", "scripting", "sidePanel", "storage"
  ].sort());
  assert.equal(manifest.host_permissions, undefined);
  assert.equal(manifest.optional_host_permissions, undefined);
  assert.equal(manifest.content_scripts, undefined);
});

test("manifest provides a remappable shortcut that opens the Krypton side panel", async () => {
  const manifestUrl = new URL("../../integrations/chrome/krypton-mv3/manifest.json", import.meta.url);
  const manifest = JSON.parse(await readFile(manifestUrl, "utf8"));
  assert.equal(manifest.commands?._execute_action?.suggested_key?.default, "Alt+Shift+K");

  const workerUrl = new URL("../../integrations/chrome/krypton-mv3/service-worker.js", import.meta.url);
  const workerSource = await readFile(workerUrl, "utf8");
  let onInstalled;
  let behavior;
  const chrome = {
    runtime: {
      onInstalled: {
        addListener(handler) { onInstalled = handler; },
      },
    },
    sidePanel: {
      setPanelBehavior(options) {
        behavior = options;
        return Promise.resolve();
      },
    },
  };
  vm.runInNewContext(workerSource, { chrome }, { filename: "service-worker.js" });
  assert.equal(typeof onInstalled, "function");
  onInstalled();
  await Promise.resolve();
  assert.equal(behavior?.openPanelOnActionClick, true);
});

