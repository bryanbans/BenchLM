# BenchLM Launch Kit & Social Preview

## 1. GitHub Repo Settings (30-Second Polish)

- **About → Description:**
  `Your own personal, powerful AI on your PC. Chat, code, and work with images, media, and files locally. Smart, secure, safe.`
- **Topics:**
  `local-ai`, `desktop-app`, `llm`, `coding-assistant`, `vision-language-model`, `offline-ai`, `llama-cpp`, `gguf`, `open-source`, `private-ai`
- **Settings → General → Social preview (`1280×640`):**
  Upload [`docs/images/social-preview.png`](images/social-preview.png).

---

## 2. Show HN (Hacker News)

**Title:**
`Show HN: BenchLM – Personal AI studio on your PC to chat, code, and work with media locally`

**Body:**
Hi HN,

I built **BenchLM** (https://github.com/bryanbans/BenchLM) to give people a fast, complete personal AI studio that runs directly on their own PC—without cloud subscriptions or raw terminal flag soup.

You open the app, install the local `llama.cpp` engine + a recommended model matched to your GPU/RAM in one click, and get one workspace to **chat, build code, and work across images and documents** locally:

- **Chat & Reason:** Run Qwen 3, DeepSeek-R1, Gemma 3, Llama 3.3, or any `.gguf` locally with adaptive Personal Tutor mode and a **1-click Second Opinion** button to cross-check answers side by side across two models.
- **Code, Preview & Dev APIs:** Preview generated HTML/Canvas/SVG apps live in a split pane, execute Python math/scripts inside a **zero-capability OS kernel sandbox** (Windows AppContainer + Job Object / POSIX `bwrap` with no network and no user-folder access), or connect **Claude Code, Continue, Cline, and Aider** via built-in local OpenAI (`/v1`) and Anthropic (`/v1/messages` SSE + tools) endpoints.
- **Images, Media & Real Office Files:** Drop in screenshots, UI sketches, diagrams, PDFs, Word (`.docx`), Excel (`.xlsx`), CSVs, and emails (`.eml`). Organize project folders into **Private Spaces** with fast on-device BM25 page retrieval, clickable `[Source: file, p. X]` page citations, and printable **Working Briefs**.
- **Smart, Secure, Safe:** GQA-aware GPU VRAM → System RAM → SSD `--mmap` memory planner (plus MoE `-ot` tensor offload), SHA-256 verified downloads, a 1-click **Offline Lock** that blocks non-`127.0.0.1` sockets in software, and 1-click local personal-ID masking.

Free & MIT open source, Python + vanilla JS + `llama-server`, with a standalone Windows x64 `.exe` and cross-platform source/CLI. Would love feedback on hardware fit, local coding workflows, and multimodal performance on your setups!

---

## 3. Reddit (`r/LocalLLaMA` & `r/selfhosted`)

**Title:**
`BenchLM: Open-source personal AI desktop studio — Chat, live HTML/SVG code preview, OS-sandboxed Python, Vision + PDF/Word/Excel Spaces, and dual OpenAI/Anthropic local APIs (MIT)`

**Body:**
Most AI options force a trade-off between renting a throttled cloud chat window or configuring raw CLI flags. I've been building **BenchLM** (https://github.com/bryanbans/BenchLM) so anyone—from everyday PC users to developers—gets a personal, powerful AI studio right on their own hardware:

1. **Chat, Code, and Media in One Local App:**
   - **Chat & Learn:** Run Qwen 3 (30B-A3B MoE), DeepSeek-R1, Gemma 3 Vision, Qwen 2.5 VL/Coder, or custom `.gguf` files. Includes **Personal Tutor** mode and **1-click Second Opinion** to compare two local models inline.
   - **Code & Build:** Live side-by-side HTML/SVG interactive preview, **1-click Run in Sandbox** for Python blocks (Windows AppContainer + Job Object kernel isolation—zero network, zero user-disk access), plus local OpenAI + Anthropic (`/v1/messages`) APIs for Claude Code, Continue, Cline, & Aider.
   - **Vision & Office Files:** Inspect images/screenshots/diagrams and natively index `.pdf`, `.docx`, `.xlsx`, `.csv`, and `.eml` folders inside persistent **Private Spaces** with clickable page citations and original PDF page previews.
2. **Smart, Secure, Safe:**
   - **Smart:** Tiered GPU VRAM → System RAM → SSD memory planner + measured tok/s calibration and multi-file coding benchmarks.
   - **Secure:** Strictly `127.0.0.1`, works 100% offline with Wi-Fi off, plus a 1-click **Offline Lock** socket guard and RAM-only **Private Sessions**.
   - **Safe:** Pinned SHA-256 downloads, OS-sandboxed execution, and 1-click local PII masking before exporting Working Briefs.

Repo & standalone Windows x64 release: https://github.com/bryanbans/BenchLM

---

## 4. X / Twitter Launch Thread

**Post 1:**
Meet **BenchLM** — your own personal, powerful AI, right on your PC.

Chat, write & preview code, and work with images, PDFs, Word, & Excel files 100% locally.

Smart with your hardware. Secure on your machine. Safe by design. 🧵👇
*(Attach `docs/images/workbench-showcase.png` or `docs/images/social-preview.png`)*

**Post 2:**
Everything in one local studio—no accounts, no rate limits, no monthly subscription:

• **Chat & Think:** Qwen 3, DeepSeek-R1, Gemma 3, Llama 3.3 + 1-click Second Opinion across models
• **Code & Build:** Live HTML/SVG split preview + 1-click OS-sandboxed Python execution
• **Media & Files:** Local Vision + `.pdf`, `.docx`, `.xlsx`, & `.eml` Private Spaces with page citations

**Post 3:**
Built for developers too:
• Point **Claude Code, Continue, Cline, or Aider** straight to BenchLM's local OpenAI & Anthropic (`/v1/messages`) endpoints
• Smart **GPU VRAM → System RAM → SSD** memory planner & MoE tensor offloading so midrange GPUs punch above their weight

**Post 4:**
Secure & safe by physics, not promises:
• Works completely offline with Wi-Fi off—plus a 1-click **Offline Lock** that blocks external sockets in software
• Zero-capability OS kernel sandbox for running generated code safely
• Free & open source (MIT): https://github.com/bryanbans/BenchLM
