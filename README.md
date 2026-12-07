<div align="center">

<!-- Animated Wave Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:020617,35:0f172a,70:1e1b4b,100:22d3ee&height=230&section=header&text=NEXORA&fontSize=72&fontColor=ffffff&fontAlignY=38&desc=AI%20Virtual%20Workspace%20%E2%80%94%20Execute%20Any%20Task%2C%20Any%20Site&descAlignY=62&descSize=19&animation=twinkling" width="100%" alt="Nexora Header Banner" />

<!-- Animated Typing Tagline -->
<a href="#architecture">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=500&size=20&duration=2800&pause=900&color=22D3EE&center=true&vCenter=true&width=760&lines=Autonomous+Browser+Execution+Engine;Real-Time+CDP+Agentic+Vision+Feed;Human-in-the-Loop+Cart+%26+Login+Checkpoints;Zero-Login+SMTP+Research-to-Inbox+Bridge" alt="Typing SVG" />
</a>

<br />

<!-- Tech & Status Badges -->
[![Python](https://img.shields.io/badge/Python-3.11%2B-020617?style=for-the-badge&logo=python&logoColor=22D3EE)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-020617?style=for-the-badge&logo=fastapi&logoColor=38BDF8)](https://fastapi.tiangolo.com/)
[![Playwright](https://img.shields.io/badge/Playwright-Stealth%20CDP-020617?style=for-the-badge&logo=playwright&logoColor=818CF8)](https://playwright.dev/)
[![Groq](https://img.shields.io/badge/Groq-gpt--oss--20b-020617?style=for-the-badge&logo=lightning&logoColor=A855F7)](https://console.groq.com/)
[![Firebase](https://img.shields.io/badge/Firestore-Real--Time%20State-020617?style=for-the-badge&logo=firebase&logoColor=F59E0B)](https://firebase.google.com/)
[![Docker](https://img.shields.io/badge/Docker-Sandboxed%20Worker-020617?style=for-the-badge&logo=docker&logoColor=38BDF8)](https://www.docker.com/)

<br />

**Plan in JSON. Execute in a real browser. Stream every frame live. Pause safely when a human decision is needed.**

[Use Case](#use-case) • [Execution Engine](#how-nexora-works) • [Architecture](#architecture) • [Setup & Run](#setup-and-run) • [Demo Workflows](#reproduce-the-demo) • [Verification](#verification)

</div>

---

<!-- Optional: Uncomment after placing your intro GIF/MP4 in assets/
<div align="center">
  <img src="assets/nexora-intro.gif" width="90%" alt="Nexora 9-Second Product Intro" />
</div>
-->

**Nexora** is an autonomous AI virtual workspace that turns natural-language commands into multi-step browser actions, live web research, automated SMTP email delivery, and cross-platform e-commerce execution—all projected back to a single split-screen dashboard through a real-time **Agentic Vision Feed**.

Instead of relying on brittle API wrappers or black-box scraping scripts, Nexora compiles each user prompt into a structured JSON action plan, executes it inside a stealth-hardened persistent Chromium session, streams live Chrome DevTools Protocol (CDP) frames through Firestore, and pauses deterministically whenever authentication or cart-state safety requires human confirmation.

## Use case

Most AI assistants stop at text generation: they can summarize a webpage you paste or suggest products to buy, but the user still has to open tabs, log in, search, pick variants, manage existing cart items, and email the results manually.

Nexora bridges cognitive reasoning and direct DOM execution inside one unified workspace across three primary workflows:

- **Web Research & Automated Delivery:** Open target URLs, extract live visible DOM content, synthesize concise summaries with Groq, and deliver finalized reports directly to any recipient via background SMTP—without hitting webmail login walls.
- **Quick-Commerce Execution (Blinkit):** Navigate Blinkit inside a persistent browser profile, detect location/login overlays, inspect existing cart state, and pause for a real-time **Keep vs. Clear Cart** dashboard decision before adding items.
- **Multi-Variant E-Commerce (Flipkart):** Search commercial products, navigate to the top result using `domcontentloaded` element waits (immune to background ad/analytics stalls), emit independent sequential variant clicks (e.g., color then storage), and add the configured product to the cart.

## How Nexora works

| | Implementation |
|---|---|
| **Execution mode** | Isolated per-task Python worker (`new_worker.py --task_id <id>`), launched dynamically by FastAPI via `docker_launcher.py` (with `Dockerfile` for containerized deployment) |
| **Planner & synthesizer** | Groq Chat Completions (`openai/gpt-oss-20b`) with strict `response_format={"type": "json_object"}` action planning |
| **Browser runtime** | Persistent Playwright Chromium (`./nexora_profile`) hardened with `playwright-stealth` and custom automation-flag suppression |
| **Live projection** | Chrome DevTools Protocol (`Page.startScreencast`) streaming throttled JPEG frames to Firestore (`live_frame`) in background threads |
| **State & human checkpoints** | Firebase Firestore (`tasks` collection) synchronizing status, progress percentages, live frames, login pauses, and cart decisions |
| **Email delivery** | Decoupled Python `smtplib` (Gmail SMTP over TLS/587) using a dedicated bot sender, plus hard domain guards blocking webmail navigation |

### 1. Deterministic JSON action planning

When a user submits a prompt from the dashboard (`localhost:3000`), FastAPI creates a Firestore document (`task_XXX`), spawns an isolated worker process, and invokes `generate_browser_plan()`. The planner maps free-form intent into a strictly typed sequence of actions:

| Domain | Supported Actions | Behavior |
|---|---|---|
| **Web Research** | `open_url`, `extract_visible_text`, `click_text`, `type_text` | Navigates arbitrary URLs and captures clean visible DOM text |
| **Blinkit** | `open_blinkit`, `blinkit_add_to_cart` | Preserves full product names, enforces login/location checks, and guards existing carts |
| **Flipkart** | `open_flipkart`, `flipkart_search_and_open`, `flipkart_select_variant`, `flipkart_add_to_cart` | Separates clean product queries from sequential singular variant steps (e.g., `"Blue"` → `"128 GB"`) |
| **Communication** | `send_email` | Queues recipient and subject for background SMTP delivery after LLM synthesis |

A hard `WEBMAIL_DOMAINS` guardrail (`mail.google.com`, `mail.yahoo.com`, `login.yahoo.com`, `outlook.live.com`, `accounts.google.com`) intercepts and skips accidental webmail `open_url` steps so the live browser never stalls on an email sign-in screen.

### 2. Dual-channel real-time projection (Agentic Vision Feed)

Rather than polling slow full-page screenshots on the main execution thread, Nexora attaches a native CDP session (`page.context.new_cdp_session(page)`) and enables `Page.startScreencast`. Incoming frames are acknowledged immediately (`Page.screencastFrameAck`), throttled to ~2 FPS (`0.5s` interval) at JPEG quality `30`, and written to Firestore inside daemon worker threads (`push_frame_to_db`). Browser automation continues at full speed while the dashboard renders a live **Agentic Vision Feed**.

### 3. Human-in-the-loop safety state machine

E-commerce automation fails—or becomes unsafe—when agents overwrite existing carts or get stuck on OTP screens. Nexora models safety pauses as first-class Firestore states:

```mermaid
stateDiagram-v2
    [*] --> queued: POST /tasks/
    queued --> running: Worker boots & plans actions
    running --> paused_for_login: Guest session detected
    paused_for_login --> running: User completes login in browser
    paused_for_login --> failed: Security timeout (not logged in)
    running --> awaiting_cart_decision: Existing items detected in cart
    awaiting_cart_decision --> running: Firestore cart_decision (keep / clear)
    running --> completed: Summary saved & SMTP email delivered
    running --> failed: Unhandled exception logged to Firestore
    completed --> [*]
    failed --> [*]
```

### 4. Resilient DOM waiting & decoupled SMTP delivery

- **No `networkidle` deadlocks:** Modern e-commerce platforms fire continuous background telemetry and ad beacons. `flipkart_service.py` uses `wait_until="domcontentloaded"`, explicit search URL transitions (`**/search**`), and target locator readiness (`a[href*="/p/"]`) so product pages never hit artificial 30-second timeouts.
- **Zero-login email pipeline:** When a prompt includes an email step, `new_worker.py` finishes all browser scraping first, closes the browser cleanly, synthesizes the extracted text with Groq, saves the report to Firestore, and dispatches the email via `email_service.py` (`smtp.gmail.com:587` with STARTTLS).

## Architecture

```mermaid
flowchart TD
    UI[Nexora Dashboard<br/>localhost:3000] -->|POST /tasks/| API[FastAPI Backend<br/>main.py + task_routes.py]
    API -->|Create task doc| FS[(Firebase Firestore<br/>tasks collection)]
    API -->|Spawn isolated worker| LAUNCH[Worker Launcher<br/>docker_launcher.py]
    LAUNCH --> WORKER[Task Worker<br/>new_worker.py --task_id]

    WORKER <-->|JSON plan & final synthesis| GROQ[Groq API<br/>openai/gpt-oss-20b]
    WORKER -->|Control persistent profile| PW[Playwright Chromium<br/>+ playwright-stealth]

    PW --> BSVC[browser_service.py<br/>Research & DOM extraction]
    PW --> BLINK[blinkit_service.py<br/>Quick-commerce & cart guard]
    PW --> FLIP[flipkart_service.py<br/>Search & multi-variant cart]

    PW -.->|CDP Page.startScreencast| THREAD[Async Frame Uploader<br/>0.5s throttled JPEG]
    THREAD -->|live_frame + progress| FS
    FS <-->|Real-time snapshot listener<br/>& cart_decision| UI

    WORKER -->|Decoupled final report| SMTP[email_service.py<br/>Gmail SMTP TLS:587]
    SMTP --> INBOX[Recipient Inbox]
```

## Technology stack

| Component | Technology |
|---|---|
| **Backend API** | Python 3.11+, FastAPI, Uvicorn |
| **AI Planning & Synthesis** | Groq API (`openai/gpt-oss-20b` with JSON mode; swappable with `openai/gpt-oss-120b` or `qwen/qwen3.8-27b`) |
| **Browser Automation** | Playwright (Sync API), `playwright-stealth`, persistent Chromium context (`./nexora_profile`) |
| **Live Video Streaming** | Chrome DevTools Protocol (`Page.startScreencast`) + Base64 JPEG frames |
| **State & Real-Time Sync** | Firebase Admin SDK, Cloud Firestore |
| **Email Transport** | Python `smtplib` + `email.mime` (Gmail SMTP STARTTLS on port `587`) |
| **Frontend Workspace** | Vanilla HTML/CSS/JS (`index.html`) served via `http.server` |
| **Isolation / Packaging** | Local subprocess isolation (`docker_launcher.py`) + `Dockerfile` for containerized worker builds |

## Setup and run

### Prerequisites

- **Python 3.11+** and **Git** on Windows (PowerShell) or Linux/macOS.
- **Windows only:** Microsoft Visual C++ Redistributable (`x64`) installed so Playwright's `greenlet` C++ extension loads cleanly:
  ```powershell
  winget install Microsoft.VCRedist.2015+.x64
  ```
- A **Groq API key** from [Groq Console](https://console.groq.com/keys).
- A **Firebase project** with Firestore enabled and a downloaded service account JSON key (`twinserviceAccountKey.json`).
- A dedicated **bot Gmail account** with 2-Step Verification enabled and a 16-character **App Password** for zero-login SMTP delivery.

### 1. Create `.venv` and install dependencies

Clone the repository and open PowerShell inside the project root (`Nexora/`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

> **Note:** Do not rename an existing `venv` folder to `.venv` on Windows—Python embeds absolute paths inside virtual environment executables. Always create `.venv` cleanly so `start_nexora.bat` resolves automatically.

### 2. Configure the environment

Place your Firebase service account file (`twinserviceAccountKey.json`) in the project root, then create a `.env` file in the same directory:

```env
FIREBASE_CREDENTIALS
GROQ_API_KEY
GEMINI_API_KEY

# Dedicated Nexora bot sender for background SMTP delivery
SENDER_EMAIL
SENDER_PASSWORD
```

Never commit `.env`, `twinserviceAccountKey.json`, or `./nexora_profile/` to version control.

### 3. Launch Nexora

**Option A — One-click Windows launcher:**
```powershell
.\start_nexora.bat
```

**Option B — Manual two-terminal launch:**
```powershell
# Terminal 1 — FastAPI backend (auto-spawns new_worker.py on every task)
.\.venv\Scripts\Activate.ps1
uvicorn main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Workspace UI server
python -m http.server 3000
```

Open **`http://localhost:3000`** in your browser. Interactive API docs are available at **`http://127.0.0.1:8000/docs`**.

> **Important:** Because `task_routes.py` automatically launches `new_worker.py` via `docker_launcher.py` on every `POST /tasks/` request, do **not** run legacy `worker.py` simultaneously or both processes will compete for queued Firestore tasks.

## Reproduce the demo

Enter any of the workflows below directly into the Nexora command bar at `http://localhost:3000` (without outer quotation marks):

<details>
<summary><strong>1. Web Research + Automated SMTP Email Delivery (Cognitive + Action Bridge)</strong></summary>

```text
Open [https://news.ycombinator.com](https://news.ycombinator.com), extract the visible text, summarize the top tech stories, and send an email to your-email@gmail.com
```

**What happens:**
1. Groq generates `open_url` → `extract_visible_text` → `send_email`.
2. Chromium opens Hacker News while the **Agentic Vision Feed** streams live frames with the `REC` indicator.
3. The browser closes cleanly (never opening a webmail login screen), Groq summarizes the scraped stories, saves the report to Firestore, and `email_service.py` delivers it directly to your inbox from `Nexora AI Agent`.

</details>

<details>
<summary><strong>2. Flipkart Multi-Variant Product Selection & Cart Addition</strong></summary>

```text
Search Flipkart for Apple iPhone 15, select Blue color and 128 GB storage, and add it to the cart
```

*(Or for a fast single-item test: `Add a Classmate Pulse Spiral Notebook to my Flipkart cart`)*

**What happens:**
1. Emits `open_flipkart` → `flipkart_search_and_open("Apple iPhone 15")` → `flipkart_select_variant("Blue")` → `flipkart_select_variant("128 GB")` → `flipkart_add_to_cart`.
2. Uses `domcontentloaded` + locator waits to avoid Flipkart's background ad-network timeouts.

</details>

<details>
<summary><strong>3. Blinkit Human-in-the-Loop Cart Decision Flow</strong></summary>

Run these two prompts back-to-back:
```text
Add Cadbury Dairy Milk Silk Oreo to my Blinkit cart
```
```text
Add Lay's India's Magic Masala Chips to my Blinkit cart
```

**What happens:**
1. On first boot of `./nexora_profile`, Nexora detects the location/login state and pauses safely so you can authenticate once (cookies persist across subsequent runs).
2. On the second run, `has_items_in_cart()` detects Oreo already in the cart, pauses at `35%` (`status: awaiting_cart_decision`), waits for your **Keep** or **Clear** selection in Firestore, executes your choice, and adds the chips.

</details>

<details>
<summary><strong>4. Cross-Platform Combined Workflow (Research + Email + Quick-Commerce)</strong></summary>

```text
Open [https://en.wikipedia.org/wiki/Cold_brew_coffee](https://en.wikipedia.org/wiki/Cold_brew_coffee), extract the text, email a short summary to your-email@gmail.com, and add Nescafe Classic Coffee to my Blinkit cart
```

**What happens:**
Demonstrates seamless transition from passive web intelligence to active DOM e-commerce inside a single browser lifecycle, followed by automated report delivery.

</details>

## Where the data lives

| Path / Store | Contents |
|---|---|
| **Firestore `tasks/{task_id}`** | Live task metadata (`command`, `status`, `progress`, `current_step`, `result`, `live_frame`, `cart_decision`, timestamps) |
| `./nexora_profile/` | Persistent local Chromium user-data directory storing site cookies and authenticated Blinkit/Flipkart sessions |
| `.env` | Local API keys (`GROQ_API_KEY`, `GEMINI_API_KEY`) and SMTP sender credentials (`SENDER_EMAIL`, `SENDER_PASSWORD`) |
| `twinserviceAccountKey.json` | Firebase Admin service account private key (git-ignored) |
| `memory.json`, `task.json`, `result.json` | Local auxiliary task/state artifacts |

## Verification

Run these isolated health checks inside your activated `(.venv)` terminal before a live demo:

```powershell
# 1. Verify Playwright + greenlet C++ DLL bindings
python -c "import greenlet; from playwright.sync_api import sync_playwright; print('Playwright OK')"

# 2. Verify active models on your Groq API key
python -c "import os; from dotenv import load_dotenv; from groq import Groq; load_dotenv(); print('\n'.join(sorted(m.id for m in Groq(api_key=os.environ.get('GROQ_API_KEY')).models.list().data)))"

# 3. Verify Firestore connectivity
python test_firebase.py

# 4. Verify background Gmail SMTP delivery (replace recipient)
python -c "from email_service import send_email; print(send_email('your-email@gmail.com', 'Nexora SMTP Check', 'SMTP pipeline operational.'))"

# 5. Debug a specific Firestore task directly with full terminal tracebacks
python new_worker.py --task_id task_054
```

## Key implementation files

| File | Responsibility |
|---|---|
| `main.py`, `task_routes.py`, `services.py` | FastAPI application, `/tasks` REST endpoints, Firestore task lifecycle creation |
| `docker_launcher.py`, `Dockerfile` | Isolated per-task worker spawning (local visible browser subprocess or container build) |
| `new_worker.py` | Core execution bridge: Groq JSON planner, CDP live frame streamer, action router, safety pauses, and final summarizer |
| `browser_service.py` | General-purpose web navigation, text extraction, click, and typing primitives |
| `blinkit_service.py` | Blinkit login detection, cart inspection, cart clearing, search, and add-to-cart automation |
| `flipkart_service.py` | Timeout-resilient Flipkart search, product opening, sequential variant selection, and cart addition |
| `email_service.py` | Decoupled Gmail SMTP TLS client with App Password space-stripping |
| `firebase_service.py` | Firestore Admin SDK client, status updates, and result persistence |
| `index.html`, `start_nexora.bat` | Split-screen AI Virtual Workspace UI with live Agentic Vision Feed and Windows launch script |

## Limitations and disclosures

- **Local prototype security boundary:** FastAPI endpoints (`/tasks/`) and the static frontend are designed for local development and live demonstrations without an external authentication gateway. Do not expose them directly to the public internet without adding auth middleware and rate limiting.
- **Third-party DOM volatility:** E-commerce services (`blinkit_service.py`, `flipkart_service.py`) interact with live production frontends whose selectors and anti-bot checks can change without notice. `playwright-stealth` and persistent profiles improve reliability, while `paused_for_login` provides manual recovery when OTPs or CAPTCHAs appear.
- **External LLM & SMTP data flow:** Prompts and truncated scraped page excerpts (`[:3000]` characters) are sent to Groq's inference API for planning and summarization. Use only authorized accounts and non-sensitive data during demos, and rotate `.env` credentials regularly.
- **Legacy script retention:** `worker.py` remains in the repository as an earlier Gemini-based polling worker; active multi-platform execution runs exclusively through `task_routes.py` → `docker_launcher.py` → `new_worker.py`.

## Resources

- [Playwright for Python — Documentation](https://playwright.dev/python/docs/intro)
- [Chrome DevTools Protocol — Page.startScreencast](https://chromedevtools.github.io/devtools-protocol/tot/Page/#method-startScreencast)
- [Groq API — Structured JSON Outputs](https://console.groq.com/docs/structured-outputs)
- [Firebase Admin Python SDK — Cloud Firestore](https://firebase.google.com/docs/firestore/quickstart)

---

<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:22d3ee,35:1e1b4b,70:0f172a,100:020617&height=110&section=footer" width="100%" alt="Nexora Footer" />
  <br />
  <strong>Nexora — plan, execute, and watch the web work in real time.</strong>
</div>