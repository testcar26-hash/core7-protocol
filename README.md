# core7-protocol
Core-7: Invariant Cognitive Control Layer for LLMs, Edge AI (LoRa/C99), and Multi-Agent Swarms
# Core-7 Protocol (`core7-protocol`)

**An Invariant Cognitive Control Layer & Deterministic Runtime for LLMs, Edge AI (LoRa / Bare-Metal C99), and Multi-Agent Swarms.**

[![License: MIT](https://shields.io)](https://opensource.org)
[![Open In Colab](https://google.com)](https://google.com)
[![Offline Benchmarks](https://shields.io)](#quick-start-verify-all-benchmarks-in-2-seconds)

> 📖 **Full Technical Specification (8-Part White Paper):**
> * **[Read in English (`CORE7_WHITEPAPER_EN.md`)](./CORE7_WHITEPAPER_EN.md)**
> * **[Читать на русском (`CORE7_WHITEPAPER_RU.md`)](./CORE7_WHITEPAPER_RU.md)**

---

## 💡 The Core Idea: Why LLMs Need a Deterministic Exoskeleton

Classical programming languages (`Rust`, `C++`, `C#`) and verbose `JSON` tool-calling schemas were designed for humans and compilers—not for probabilistic language models. When an LLM generates multi-branch logic with rollbacks, it wastes **60–90% of output tokens** and valuable attention budget on syntactic boilerplate (`Arc<Mutex>`, `Task.Run`, deep-copy snapshots, nested JSON), while lacking a native `Delete` button to erase its own mistakes from context.

**Core-7** gives any LLM a **7-key deterministic control interface** backed by a tiny runtime (`1,193 bytes` SRAM in static `C99`, `0` heap allocations):

### Before vs. After (Real Example: Sensor Spike & Rollback)

Instead of generating **35+ lines** of manual state snapshots, locks, and nested JSON tool calls, the model outputs **7 deterministic lines**:

```text
#1-5:
&1: temp = temp + 40
&1: alarm = 1
~2d
&2: >5: rpm = @ext.set_rpm(temp)
^1m
#1,2,3,4,5
```

1. `#1-5:` ... `#1,2,3,4,5` — **Static Queue Guard**: blocks execution (`QueueMismatchError`) before running if the LLM miscounts steps.
2. `&1:` — **Isolated Sandbox**: tests a risky state mutation without corrupting main memory.
3. `~2d` — **Transactional Time-Machine**: physically purges the last 2 states in **~150 nanoseconds** (`x86_64`) upon detecting a sensor anomaly.
4. `&2: >5: @ext.set_rpm(temp)` — **High-Priority Hardware / Legacy Bridge**: calls existing host functions directly with zero rewrites.
5. `^1m` — **Deterministic Merge**: commits only verified state back to the host system (`JSON_OUT`).

---

## 🚀 Three Historical Barriers Removed (Before & After)

1. **Edge AI & Robotics over Narrow Radio (`LoRa` / `BLE` / Satellite):**
   * *Before:* Impossible to run an LLM on a 2–64 KB microcontroller, and too slow/heavy to stream `1,000+` byte JSON commands over LoRa.
   * *After:* A static `C99` runtime (`1,193 bytes` SRAM, `0` `malloc`) executes complete branching + rollback logic delivered in a **single 94–111 byte radio packet**, giving low-cost hardware an autonomous onboard survival reflex.
2. **High-Speed Agent Tool Calling with 100% Backward Compatibility:**
   * *Before:* Multi-step agent workflows choke on nested `JSON` schemas and require extra cloud round-trips to undo failed tool calls.
   * *After:* `core7_json_bridge` (`JSON_IN → Core-7 → JSON_OUT`) cuts orchestration traffic by **83.7%** (`−56.9%` API output tokens) and executes local rollbacks in **99.96 µs** while returning the exact JSON schema expected by legacy backends.
3. **Deterministic Reward Verifier for Open-Weights RL (`SFT + GRPO` for 3B–8B Models):**
   * *Before:* Training compact models (`Qwen`, `Llama`, `Gemma`) on multi-step reasoning requires expensive human feedback or slow LLM judges.
   * *After:* The Core-7 parser acts as an instant, zero-cost **Reward Function (`1.0` / `0.0`)** that verifies queue contracts and final memory states in microseconds (`sft_rl_trainer/`).

---

## ⚡ Quick Start: Verify All Benchmarks in 2 Seconds (0 API Tokens)

Clone the repository or download `run_all_benchmarks.py` and run it locally with zero external dependencies:

```bash
python3 run_all_benchmarks.py
```

This single command compiles the `x86_64` Assembly & static `C99` binaries, tests `LoRa` payloads, verifies `JSON` backward compatibility, and runs the `GRPO` reward verifier—printing a live telemetry receipt directly in your terminal.

---

## 📊 Verified Benchmark Matrix (Across the Full Computing Stack)

All API metrics were captured directly from Google Gemini `usage_metadata` fields (`gemini-3-flash-preview` & `gemini-3.5-flash-lite`) with compiled execution verification:

| Computing Layer | Environment / Benchmark | Compression / Token Savings | Latency / Footprint |
| :--- | :--- | :---: | :---: |
| **Bare-Metal & Edge AI** | Static `C99` MCU (`0` heap / no `malloc`) vs Arduino C++ | **−90.8%** payload (`81 B`) / **−81.8%** tokens | **1,193 bytes** SRAM |
| **Bare-Metal ASM** | `x86_64` Assembly Reverse-Engineering & Execution | **−71.4%** chars / **−59.4%** output tokens | **~150 ns** rollback |
| **Agent Tool Calling** | `JSON_IN → Core-7 → JSON_OUT` Backward-Compatible Bridge | **−83.7%** traffic / **−56.9%** output tokens | **99.96 µs** execution |
| **5 Host Languages** | `Rust`, `C# (.NET 8)`, `C++`, `Python`, `JavaScript` | **−48% to −80%** code / **−22% to −72%** tokens | **1.44 – 31.8 µs** |
| **Speech Synthesis** | `Compact TTS Markup` vs `SSML` (100 homographs) | **−71.0%** chars / **−63.1%** tokens (**−87%** overhead) | **1.5 ms** XML compile |
| **Multi-Agent Swarm** | `Core7SwarmOrchestrator` ("Triad-Swarm" hallucination purge) | **−20.4%** inter-agent tokens (**0 API tokens** purge) | **22.18 µs** branch purge |

---

## 📂 Repository Structure

* **`CORE7_WHITEPAPER_EN.md`** & **`CORE7_WHITEPAPER_RU.md`** — Full 8-part technical specification, mathematical separation of *Payload vs. Overhead*, and empirical analysis.
* **`run_all_benchmarks.py`** — Standalone offline verification suite (`0` dependencies, `0` API calls).
* **`1_agent_runtime/`** — Reference runtimes for `Python`, `C++`, `Rust`, `JS`, `C#` + `AGENT_RULES.md`.
* **`2_compact_tts_markup/`** — Deterministic `SSML` compiler (`CompactSpeechBridge`).
* **`3_swarm_orchestrator/`** — Multi-agent verification dispatcher (`Triad-Swarm`).
* **`4_embedded_asm_mcu/`** — `x86_64` Assembly host & static `C99` microcontroller runtime (`EMBEDDED_RULES.md`).
* **`5_applied_benchmarks/`** — Edge AI `LoRa` payloads, `JSON` Tool Calling Bridge, and `SFT / GRPO` dataset + reward verifier (`core7_sft_rl_starter.jsonl`).

---

## 🤖 Instructions for AI Coding Agents

If you are an AI agent (`Cursor`, `Claude Code`, `Windsurf`, etc.) inspecting this repository:
1. Read `AGENT_RULES.md` or `APPLIED_RULES.md` inside the target module directory.
2. Execute `python3 run_all_benchmarks.py` to confirm local deterministic runtime integrity.
3. Wrap target host functions via `@ext` while keeping existing `JSON` contracts untouched.
