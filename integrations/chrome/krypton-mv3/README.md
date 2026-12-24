# Krypton Selected Context — Chrome Manifest V3

**Status:** source implementation / local developer integration; not installed or connected by this PR.

## What it does

- Opens a Chrome side panel from the toolbar action.
- Captures either the current text selection or visible page text only after the user presses the corresponding button.
- Strips URL credentials, query strings and fragments before storing page provenance.
- Keeps a new capture in the side-panel preview only; it is not written to chrome.storage.local until the user explicitly prepares a local proposal or exports JSON. The edited preview is what gets persisted to the bounded outbox. Previously saved outbox records are not automatically deleted; use Clear local outbox if you want to remove them. Browser extension storage is not encrypted by this feature; never select passwords, API keys, wallet secrets or personal data you do not intend to retain.
- When the optional Native Messaging host is installed, calls the existing SUPER UniversalContextUnit and prepares a TaskProposal.
- Shows YES / EDIT / NO typed local decisions on a prepared proposal.

## What it does not do

No background tab crawling, all-tabs access, cookies, passwords, Chrome profile files, history, hidden form scraping, process-memory capture, screen recording, microphone capture, shell execution, arbitrary file access, remote server calls, wallet signing, Web3 payment sending or task dispatch.

A local YES is only an owner decision record in this browser-local outbox. It is not a Miniature ActionGrant and never starts Codex, Hermes, a PC command or a worker. EDIT requires rebuilding the proposal. NO marks it rejected.

## Install for development

1. Open chrome://extensions, enable Developer mode and choose Load unpacked.
2. Select this directory: integrations/chrome/krypton-mv3.
3. Copy the extension ID shown by Chrome.
4. Build the optional host executable from the repository root using scripts/build_krypton_native_host.ps1. This requires PyInstaller to already be available in the chosen Python environment.
5. Register the executable with scripts/install_krypton_native_host.ps1 -ExtensionId <32-character-extension-id> -HostExePath <absolute-path-to-exe>.
6. Reopen the side panel and test with non-sensitive text from a public page.

The installer registers the host only for the current Windows user and the exact extension ID. It does not install the Chrome extension. No host is installed automatically by this PR.

## Integration next

Miniature must consume the returned TaskProposal through its existing TaskEnvelope / ActionGrant / ApprovalReceipt contract. It must revalidate actor, tenant, workspace, digest, expiry, exact repository/path scope, budget, current STOP state and idempotency before creating a real grant. Never treat the extension's local YES event as a server authorization.
