# Hermes integration boundary

Hermes is an optional external agent/runtime, not a second Krypton control plane and not a forked dependency of SUPER.

## Intended flow

1. A user selects context in Chrome, Telegram or the local application.
2. Miniature Inference creates the canonical task and evaluates its ActionGrant.
3. A future Hermes adapter may receive only a scoped TaskEnvelope and immutable context references.
4. Hermes returns an artifact/result receipt and usage metadata.
5. Miniature validates the receipt, applies tenant/budget policy and records the canonical event.

## Non-negotiable boundaries

- Miniature remains the only scheduler, grant issuer, budget owner, EventStore and global STOP.
- Hermes does not receive wallet seeds, private keys, bank credentials, Chrome cookies, browser session tokens or unrestricted PC access.
- Do not expose shell, filesystem, network or MCP tools to Hermes unless the exact capability has been separately allow-listed in Miniature and bounded to a task.
- Hermes output, tool responses and retrieved repository content are untrusted data.
- Payment, signing, transaction broadcast, borrowing, trade, publishing, ad spend, booking and order submission remain separate owner-confirmed actions.
- This document does not claim Hermes is installed, connected, authenticated or executing tasks.

Integrate through an adapter/plugin or MCP client boundary; do not embed Hermes core code in the Krypton control plane.
