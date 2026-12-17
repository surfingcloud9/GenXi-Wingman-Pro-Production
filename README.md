# GenXi Wingman Pro — Production

**GenXi Automation Technologies Inc.**

Sovereign AI command center with AI Council Protocol.

## Architecture

- **Local-only inference** — 8 models on allow-list, zero cloud dependency
- **Zero-trust network** — localhost only, all remote APIs disabled
- **AI Council Pipeline** — Gateway → Gate A → Analyzer → Selector → RouterExecutor
- **Audit ledger** — SQLite WAL append-only chain-of-custody
- **Multi-node Tailscale mesh** — NucBox, Raspberry Pi, Alienware

## Council Modules

| Module | Purpose |
|---|---|
| `core/localinfer.py` | Model allow-list + network seal |
| `core/gate_a_intention_validator.py` | Gate A + intent classification |
| `core/analyzer.py` | Prompt complexity analyzer |
| `core/selector.py` | Model selector with failover |
| `core/router_executor.py` | Ollama executor with retry |
| `core/audit_ledger.py` | Audit log (SQLite WAL) |
| `core/zerino_orchestrator.py` | Consensus/arbitration |
| `core/council_router.py` | FastAPI router + pipeline |

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/council` | POST | Full council pipeline |
| `/api/council/status` | GET | Council health |
| `/api/council/state` | GET/POST | State management |
| `/consensus/status` | GET | Zerino consensus |
| `/ledger/trace` | GET | Audit log trace |

## Hardware

- **CPU:** AMD Ryzen AI MAX+ 395 (16 cores)
- **GPU:** AMD Radeon 8060S
- **RAM:** 32 GB LPDDR5X
- **Backends:** llamacpp-vulkan, flm-npu

## Status

- Council modules: **Tested and verified**
- Company: **GenXi Automation Technologies Inc.**
- Repo: **Production-ready**