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

async function loadPanel(sourceText) {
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
  const storage = { [STORAGE_KEY]: [record] };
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
    crypto: webcrypto,
    Date,
    JSON,
    String,
    Error,
  };
  vm.runInNewContext(await readFile(SCRIPT, "utf8"), context, { filename: "sidepanel.js" });
  await new Promise((resolve) => setImmediate(resolve));
  element("source-text").value = sourceText;
  return { element, storage, blobs, writePromise, get clickedAnchor() { return clickedAnchor; } };
}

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
