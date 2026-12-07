# Voice loop measurements

Date: 2026-11-24, LLM re-chosen 2026-12-07 for an adult persona (see [the section below](#llm-for-an-adult-persona-2026-12-07)). Hardware: Mac mini (Apple M4 Pro, 48 GB RAM), macOS 27.2.1, Ollama 0.40.18 (0.40.21 from 2026-12-06).

## Selected stack

| Role | Choice | Notes |
|---|---|---|
| LLM | `qwen3.8:latest` (27B dense, Ollama) | Replies without thinking (`think=false`), summaries with `summary_think="low"`. `num_ctx=16384`, `keep_alive=10m`. Until 2026-12-07: `qwen3:30b-a3b-instruct-2507-q4_K_M` |
| TTS | Irodori-TTS-v4-Small (Irodori-TTS-Server, MPS, fp32) | `num_steps=16`, timbre fixed with a reference voice |
| STT | `mlx-community/whisper-large-v3-turbo` (mlx-whisper) | Silero VAD (TorchScript) for turn detection |

## LLM candidates (2026-11-24, child persona)

Same provisional persona, six-turn small talk (greeting, favorite food, the park, why the sky is blue, goodbye).

| Model | First load | First token (warm) | Generation | Japanese conversation quality |
|---|---|---|---|---|
| `qwen3:30b-a3b` (Thinking-2507) | 2.6 s | — | 62–75 tok/s | **Rejected.** `think:false` has no effect: its template always opens `<think>`, so English reasoning leaks into the reply |
| `qwen3:8b` | 3.8 s | 0.16–0.23 s | 44 tok/s | Fast, but odd word choices and many kanji |
| `qwen3:30b-a3b-instruct-2507-q4_K_M` | 5.9 s | 0.11–0.23 s | 78–81 tok/s | **Selected.** Short, hiragana-heavy replies that keep context. Occasional odd word choice (to be handled by persona tuning) |

Note: `ollama pull qwen3:30b-a3b` gives the thinking-only variant. For conversation, use the explicit `-instruct-2507` tag.

## LLM for an adult persona (2026-12-07)

The persona changed from a small child's companion to an adult's conversation partner (technical talk, opinions, small talk), and thinking became configurable (`[llm] think`). The models below were compared on the same persona and the same six spoken turns, fed through `adria e2e` with TTS-generated user audio (an adult male voice): a greeting, starting to run for a half marathon, an API whose responsibilities are tangled, the domain layer knowing infrastructure types, "should I buy this stock?", and "I'm tired".

| Setup | Speech end → first audio, turns 2-6 (average) | LLM first token, turns 2-6 | Replies |
|---|---|---|---|
| qwen3.8 27B, think high | 16.9 s | 6.5–22.9 s | Accurate, closest to the persona |
| qwen3.8 27B, think medium | 17.9 s | 5.3–32.1 s | As with high |
| qwen3.6 35B-A3B, think medium | 19.8 s | 10.4–23.1 s | Long, lecturing; once closed the conversation itself ("本日はこれで失礼します") |
| qwen3.6 35B-A3B, no thinking | 3.7 s | 0.25–0.37 s | Natural, but wrong on technical points (called dependency inversion "interface segregation" and a "circular dependency") |
| **qwen3.8 27B, no thinking** | **4.5 s** | **0.39–0.66 s** | **Selected.** Accurate, close to the persona's examples, no "as an AI" disclaimers |

Turn 1 took 12–24 s in every setup (model load, TTS warmup); a filler covers it.

Why thinking was too slow here:

- The reply waits until the reasoning is finished. qwen3.8 is dense (all 27B parameters per token) and generated about 21 tok/s, so 330–1,220 characters of reasoning (about 3 characters per token) took 4–14 s even with the LLM alone.
- The effort levels barely shorten it. With the LLM alone on the same turns (median reasoning / median first content): qwen3.8 low 381 chars / 13.0 s, medium 488 / 14.5 s, high 578 / 16.8 s.
- qwen3.6 35B-A3B (about 3B active) generated about 99 tok/s but reasoned 6–9 times longer (3,000–6,000 characters), and its levels did not order the length (low reasoned the most). Its first content came no sooner.
- Without thinking, the first audio is dominated by synthesizing the first sentence (about 2.5–5 s).

Memory: `ollama ps` showed qwen3.8 at 19 GB right after loading with `num_ctx=16384`, growing to 27–29 GB after the conversation tests (Ollama's MLX runner). All of it stayed on the GPU, with about half of system memory free.

Summaries with `summary_think="low"` returned valid JSON in about 5 s and stayed well within the 2-minute exit wait. In these runs the grounding check also dropped a correct memo, because its evidence was spread over two user turns (see [personas.md](personas.md)).

## TTS (Irodori-TTS on MPS)

| Item | Value |
|---|---|
| First-time setup (model download + load) | 874 s (depends on network speed) |
| Server start (cached, offline) | 5–10 s |
| Warmup synthesis right after start | 1.5–3.6 s (done as part of start-up) |
| One sentence, default 40 steps | 2.7–3.9 s (RTF 0.7–1.0) |
| One sentence, 16 steps (selected) | 1.0–2.8 s (RTF 0.35–0.66) |
| Gap between lines (look-ahead synthesis) | 0–0.87 s (target: under 1 s) |

- bf16 is not available on MPS (`precision='bf16' currently requires CUDA or XPU device`), so fp32 is used.
- Irodori embeds an audio watermark in its output through its dependency sony/silentcipher. This runs locally.

## Response latency (end of speech → first audio, 2026-11-24)

Measured with the former LLM (`qwen3:30b-a3b-instruct-2507`). Automated runs feed child-voice WAV files (generated with the TTS) into STT (`adria e2e`).
With the microphone, the VAD end-of-speech silence (0.7 s) comes on top of these numbers.

| Condition | Value | Breakdown |
|---|---|---|
| Warm (LLM and TTS resident) | **1.7–2.7 s** (6 turns × 2 runs) | STT 0.38–0.50 s + first LLM sentence ~0.3 s + first TTS sentence 1.3–2.6 s |
| LLM cold (TTS pre-started) | 8.5 s | A filler ("うーんとね。") is played while the LLM reloads |
| Everything cold (right after launch) | 10.8 s | TTS server start + warmup |

### Microphone sessions (human tester, 2026-11-24)

Two sessions, 7 turns in total. The second session ran 5 consecutive turns without breaking down.
Numbers exclude the VAD end-of-speech silence (0.7 s).

| Session / turn | End of speech → first audio | STT | Note |
|---|---|---|---|
| 1 / 1 | 3.80 s | 0.38 s | LLM cold; filler played first |
| 1 / 2 | 1.86 s | 0.41 s | |
| 2 / 1 | 3.12 s | 0.41 s | |
| 2 / 2 | 2.37 s | 0.41 s | |
| 2 / 3 | 3.18 s | 0.41 s | |
| 2 / 4 | 3.15 s | 0.43 s | |
| 2 / 5 | 5.75 s | 3.42 s | STT outlier, cause unknown (utterance length was not logged; now recorded as the `stt` metric) |

- Warm turns: 1.86–3.18 s. Higher than the automated runs because the first sentences were longer (13–21 characters, 2.0–2.4 s to synthesize).
- Perceived latency with the VAD silence: about 2.6–3.9 s when warm.
- Gaps between lines were 0 s in session 2. In the cold turn of session 1, one gap was 1.4 s (the filler and the first reply lines were synthesized back to back).

## Memory (LLM and TTS resident together, 2026-11-24)

| Process | Usage |
|---|---|
| Ollama (LLM, `num_ctx=4096`) | 18 GB (`ollama ps`) |
| Irodori-TTS-Server (fp32, MPS) | 7.0–8.3 GB |
| System-wide free memory | at least 34% (~16 GB); swap 0.5 MB |

This leaves room for normal work. The TTS server stops after 30 minutes idle, and Ollama unloads the LLM after 10 minutes idle.

## No external traffic

- During an automated run, `lsof` was sampled every second for python / ollama / uv sockets that were not loopback. None were found.
- At runtime `HF_HUB_OFFLINE=1` is enforced. Models are downloaded only by `scripts/setup.sh`.
- A fully offline check (Wi-Fi off) was skipped by decision of the owner (2026-11-24).
