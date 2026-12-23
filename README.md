# Core-7: A 7-Key Deterministic Control Panel for LLMs, Microcontrollers & Agent Swarms

**Open in Google Colab:** https://colab.research.google.com/drive/1pxKhPjAvsgLUlmf-rEMxlpKOzmIb20XM?usp=sharing

**Full Technical White Paper:** see `CORE7_WHITEPAPER_EN.md` (English) and `CORE7_WHITEPAPER_RU.md` (Russian) in this repository.

---

## Don't Waste Time Reading — Just Feed This Repo to Your AI Agent

You don't need to manually dig through the code. If you use **Cursor, Claude Code, Windsurf, ChatGPT, or a local coding agent**, simply paste the link to this repository (or clone it) and give your agent this prompt:

> "Explore this repository (read `README.md` and the `*_RULES.md` files inside the folders). Run `python3 run_all_benchmarks.py` to verify everything on my machine. Then explain Core-7 to me and adapt this deterministic runtime to my current task using the `@ext` bridge."

**Your agent will figure out the entire architecture, verify the benchmarks in 2 seconds, and wire it into your project automatically.**

---

## Why This Exists (No Hype, No Ego)

I don't have a CS degree or a VC budget. While working with LLMs, I ran into a fundamental bottleneck: we force probabilistic neural networks to print mountains of syntactic boilerplate (`Arc<Mutex>`, `Task.Run`, nested `JSON` schemas, and `SSML` XML tags). This wastes **60–90% of output tokens**, crowds out the attention window, and worst of all — LLMs have no `Delete` key to erase their own mistakes.

**The Fix:** Leave existing languages untouched, and give the LLM a **7-symbol deterministic control panel** backed by a tiny runtime (`1,193 bytes` of static SRAM in `C99`, zero `malloc`).

---

## Before & After in 10 Seconds

Instead of generating **35+ lines** of manual state snapshots, locks, and nested JSON tool calls, the model outputs **7 lines** (**105 bytes** total):

```text
#1-5:
&1: temp = temp + 40
&1: alarm = 1
~2d
&2: >5: rpm = @ext.set_rpm(temp)
^1m
#1,2,3,4,5
```

* `#1-5:` ... `#1,2,3,4,5` — **Queue Guard:** If the LLM miscounts steps, the runtime blocks execution (`QueueMismatchError`) before touching hardware.
* `&1:` — **Sandbox Branch:** Tests risky logic in isolation without mutating main memory.
* `~2d` — **Time-Machine Rollback:** Physically erases the last 2 states in **~150 ns** (`x86_64`) or microseconds in static SRAM.
* `&2: >5: @ext.set_rpm(temp)` — **Hardware & Legacy Bridge:** Calls your existing `C`, `Rust`, `C#`, `Python`, or `Assembly` functions with zero rewrites.
* `^1m` — **Deterministic Merge:** Commits only verified state back to your host (`JSON_OUT`).

---

## Verified Benchmarks (`python3 run_all_benchmarks.py`)

Run `python3 run_all_benchmarks.py` with zero API keys or internet access — it recompiles the binaries and reproduces the metrics on your machine in 2 seconds:

| Stack Layer | Environment / Benchmark | Compression / Savings | Speed / Footprint |
| :--- | :--- | :---: | :---: |
| **Edge AI & LoRa** | Static `C99` MCU (`0` `malloc`) vs Arduino C++ | **-90.8%** payload (`81 B`) / **-81.8%** tokens | **1,193 bytes** SRAM |
| **Bare-Metal ASM** | `x86_64` Assembly Reverse-Engineering & Execution | **-71.4%** chars / **-59.4%** tokens | **~150 ns** rollback |
| **Agent Tool Calling** | `JSON_IN -> Core-7 -> JSON_OUT` Bridge | **-83.7%** traffic / **-56.9%** tokens | **99.96 us** execution |
| **5 Host Languages** | `Rust`, `C# (.NET 8)`, `C++`, `Python`, `JS` | **-48% to -80%** code / **-22% to -72%** tokens | **1.44 - 31.8 us** |
| **Speech (TTS)** | `Compact TTS Markup` vs `SSML` | **-63.1%** tokens (**-87%** overhead) | **1.5 ms** XML compile |
| **Agent Swarms** | `Core7SwarmOrchestrator` (hallucination purge) | **-20.4%** traffic (**0 API tokens** rollback) | **22.18 us** purge |

---

## What's Inside This Repository

* `CORE7_WHITEPAPER_EN.md` & `CORE7_WHITEPAPER_RU.md` — Complete 8-part technical specification.
* `run_all_benchmarks.py` — Single-command offline verification script (`0` external dependencies).
* `1_agent_runtime/` — Reference runtimes for `Python`, `C++`, `Rust`, `JS`, `C#` + `AGENT_RULES.md`.
* `2_compact_tts_markup/` — Deterministic `SSML` compiler (`CompactSpeechBridge`).
* `3_swarm_orchestrator/` — Multi-agent verification dispatcher (`Triad-Swarm`).
* `4_embedded_asm_mcu/` — `x86_64` Assembly host & static `C99` microcontroller runtime.
* `5_applied_benchmarks/` — Edge AI `LoRa` payloads (`94-111 B`), `JSON` Tool Bridge, and `SFT / GRPO` dataset + reward verifier (`3B-8B` models).

---

`Topics:` `llm-agents` `tool-calling` `edge-ai` `lora` `embedded-c` `c99` `x86-assembly` `reinforcement-learning` `grpo` `swarm-intelligence`
