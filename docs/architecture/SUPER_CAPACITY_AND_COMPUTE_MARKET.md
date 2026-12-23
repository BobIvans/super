# SUPER Capacity Planner — simulation only

This capability estimates whether a proposed workload fits a declared CPU/RAM/GPU/concurrency/budget profile. It does not launch agents or processes and is not a second scheduler.

## Ownership

- Miniature Inference owns the only production Task DAG, admission policy, scheduler, budget, grants and dispatch.
- SUPER exposes worker capability estimates and benchmark receipts.
- This module is a pure planning function, not a runtime or supervisor.

## 1,000-task / one-hour experiment

The API accepts up to 100,000 logical work items. A test constructs 1,000 tiny read-only tasks and simulates a bounded profile. A separate homogeneous estimator computes an upper-bound count for identical tasks. This does not imply 1,000 concurrently-running agents; a "task" is a unit of work, not necessarily a separate model or process.

Every real capacity statement must use measured per-class duration, CPU, peak RSS, GPU memory, network rate limits, provider quotas and per-task cost. The estimator's numbers are planning inputs only. Before claiming throughput, run an opt-in benchmark on the target machine and record p50/p95/p99 plus failed/retried tasks.

## RAM / GPU resource market

Represent supply as contracted or customer-owned resources with:
- provider and machine identity, region, GPU model/count/VRAM, CPU, host RAM, disk and network;
- verified idle windows, uptime/heartbeat, benchmark receipt and price per GPU-second;
- licence/contract class, permitted workloads, data residency and revocation path;
- owner consent, resource caps, payout terms and abuse isolation for edge nodes.

Do not count promotional or research credits as resellable supply unless their terms explicitly allow resale. Do not pool consumer subscription quotas, OAuth sessions, cookies, personal tokens or login state. No resource should be advertised as available until its source, terms, performance and price are verified.

## Revenue model

Separate product revenue from cost of goods sold:
- SaaS subscription and onboarding revenue;
- usage-based API tokens, GPU-seconds, media render seconds and storage;
- marketplace take rate only on authorized commercial capacity;
- compute/API/media COGS, payment fees, support, storage, tax/VAT and refund reserve.

Profit = collected revenue minus all direct and operating costs, refunds, taxes and failed-job credits. An arbitrage simulation or an AI token count is not revenue.

## Web3 / flashloan boundary

Live DEX trades, wallet signatures, transaction send, borrowing and flashloan execution are not part of this module. Any route analysis belongs in read-only research and offline fork/paper simulation, with fees, slippage, liquidity, latency, reverts, lender availability and adversarial MEV explicitly represented. No guaranteed arbitrage profit.

## Four-GPU and local 16-GB host

A declared four-GPU profile is only a simulation fixture. Actual capacity is determined by GPU model, VRAM, interconnect, host RAM, model weight/KV footprint, context length, concurrency, thermal/power and software backend. A 16-GB RAM PC is a useful local controller, transcription/indexing and lightweight code-planning node; do not assume it can host large inference models or 1,000 OS processes.

## Promotion requirements

- benchmark each workload class separately on actual hardware;
- cap queues, RAM, GPU and provider rates;
- enforce explicit zero budget unless a user-approved budget grant is supplied;
- record estimates and receipts separately from actuals;
- leave all external effects blocked until their own authority and approval contract is present.
