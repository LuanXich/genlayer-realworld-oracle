# 🔮 RealWorldOracle — A GenLayer Tutorial

> **From Zero to GenLayer** · Mission 1 Submission  
> A hands-on tutorial building a trustless real-world event oracle using Python Intelligent Contracts, GenLayer Studio, and the Equivalence Principle.

[![GenLayer](https://img.shields.io/badge/Built%20on-GenLayer-6C5CE7)](https://genlayer.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)

---

## 📖 What You Will Build

A decentralized oracle that answers **real-world yes/no questions** (sports results, election outcomes, news events) by:

1. Fetching live data from any public URL
2. Running an **LLM jury** on every validator node
3. Reaching trustless consensus via GenLayer's **Equivalence Principle**
4. Storing the final verdict permanently on-chain — no middlemen

**Example use-cases:**

| Question | Source URL |
|---|---|
| Did Arsenal win the Premier League 2024-25? | Wikipedia |
| Is Bitcoin above $100,000 today? | CoinMarketCap |
| Did the US Federal Reserve cut rates in May 2025? | Fed website |

Traditional smart contracts **cannot do this** — they need a trusted oracle service (Chainlink, etc.) to feed external data. With GenLayer, the oracle logic *is* the contract.

---

## 🧠 Core Concepts (Read This First)

### 1. What is GenLayer?

GenLayer is an AI-native blockchain where validators don't just execute code — they also run LLMs and browse the web. This turns subjective, real-world questions into on-chain facts.

### 2. Optimistic Democracy Consensus

When a transaction is submitted, GenLayer:

1. Randomly picks a set of **validators** (like a jury)
2. One validator acts as **Leader** and proposes a result
3. The other validators independently verify the result
4. If enough validators agree, the result is committed

No single entity controls the outcome. The consensus is democratic and on-chain.

```
         Transaction submitted
                  │
        ┌─────────▼─────────┐
        │   Leader Validator │  ← Executes contract + LLM
        └─────────┬─────────┘
                  │ proposes result
     ┌────────────┼────────────┐
     ▼            ▼            ▼
 Validator 2  Validator 3  Validator 4   ← Each re-runs independently
     │            │            │
     └────────────┼────────────┘
                  │ majority agrees?
                  ▼
           ✅ Result committed on-chain
```

### 3. The Equivalence Principle

LLMs are non-deterministic — two validators running the same prompt may get slightly different text. The **Equivalence Principle** solves this by defining what "agree" means:

| Method | When to use |
|---|---|
| `gl.eq_principle_strict_eq()` | Structured output (JSON) — exact match required |
| `gl.eq_principle_llm_eq()` | Subjective text — LLM decides if outputs are equivalent |

In our oracle, we use `strict_eq` because we ask validators to return **structured JSON** (`{"outcome": "YES", ...}`), making comparison reliable.

### 4. Non-deterministic Blocks

Web fetching and LLM calls are **non-deterministic** (results may vary). GenLayer requires you to isolate them inside a plain inner function:

```python
# ✅ Correct — non-deterministic work is isolated
def my_non_det_block():
    page = gl.get_webpage(url, mode="text")
    return gl.exec_prompt(prompt)

result = gl.eq_principle_strict_eq(my_non_det_block)

# ❌ Wrong — calling gl.get_webpage directly
result = gl.get_webpage(url, mode="text")  # will throw an error
```

---

## 🛠️ Prerequisites

| Tool | Version | Install |
|---|---|---|
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| Python | 3.10+ | [python.org](https://python.org) |
| GenLayer CLI | latest | `npm install -g genlayer` |
| GenLayer Studio | — | [studio.genlayer.com](https://studio.genlayer.com) (hosted) |
| Git | any | [git-scm.com](https://git-scm.com) |

---

## 🚀 Step-by-Step Tutorial

### Step 1 — Fork and Clone This Repo

```bash
# On GitHub: click "Fork" on this repo, then:
git clone https://github.com/YOUR_USERNAME/genlayer-realworld-oracle
cd genlayer-realworld-oracle
```

### Step 2 — Open GenLayer Studio

Go to [studio.genlayer.com](https://studio.genlayer.com) in your browser.

This is the development environment where you will:
- Write and test Intelligent Contracts
- Deploy to the test network
- Interact with deployed contracts

You will see a code editor, a contract explorer, and a transaction panel.

### Step 3 — Read the Contract

Open `contracts/realworld_oracle.py` and read through it. The contract has:

- **`register_event()`** — stores a question + source URL on-chain
- **`resolve_event()`** — fetches the URL, runs LLM, reaches consensus
- **`get_event()` / `get_all_events()`** — read-only views

The key section is inside `resolve_event()`:

```python
def fetch_and_decide() -> str:
    # Fetch live web data
    page_text = gl.get_webpage(source_url, mode="text")
    evidence = page_text[:6000]

    # Build prompt for the LLM jury
    prompt = f"""You are a neutral fact-checker...
    QUESTION: {question}
    CRITERIA: {criteria}
    EVIDENCE: {evidence}
    Respond ONLY with JSON: {{"outcome": "YES" or "NO", ...}}"""

    raw = gl.exec_prompt(prompt)
    return raw.strip()

# Every validator runs fetch_and_decide() independently.
# Consensus is reached when their JSON outputs match.
result = gl.eq_principle_strict_eq(fetch_and_decide)
```

### Step 4 — Paste the Contract into GenLayer Studio

1. In GenLayer Studio, click **"New Contract"**
2. Paste the full contents of `contracts/realworld_oracle.py`
3. Click **"Deploy"** — no constructor arguments needed
4. Wait for the transaction to confirm (usually a few seconds on Studio)
5. Copy the **contract address** shown in the output panel

### Step 5 — Register a Real-World Event

In the Studio's **"Interact"** panel, call `register_event` with:

```
question:              "Did the Chicago Bulls win an NBA game in March 2025?"
source_url:            "https://www.nba.com/standings"
resolution_criteria:   "The Bulls are listed as having won at least one game in March 2025."
deadline_unix:         1743379200
```

> **Tip:** Use a Unix timestamp calculator to convert a future date. For testing, use a past date so you can immediately resolve.

You will get back an **event ID** (starting from 0).

### Step 6 — Resolve the Event

Call `resolve_event` with the event ID you just received (e.g., `0`).

Watch the Studio logs — you will see:
1. The contract fetching the source URL
2. The LLM building a verdict
3. Validators reaching consensus
4. The result committed to state

Then call `get_event(0)` to see the final outcome:

```json
{
  "id": 0,
  "question": "Did the Chicago Bulls win an NBA game in March 2025?",
  "status": "resolved",
  "outcome": true,
  "reasoning": "The standings page lists the Bulls with wins recorded in March 2025.",
  ...
}
```

### Step 7 — Deploy with GenLayer CLI (optional, for local development)

If you prefer working locally:

```bash
# Install dependencies
npm install

# Connect to GenLayer Studio network
genlayer network

# Deploy the contract
genlayer deploy
```

The deploy script in `deploy/deployScript.ts` handles everything.

---

## 📂 Project Structure

```
genlayer-realworld-oracle/
├── contracts/
│   └── realworld_oracle.py    ← The Intelligent Contract
├── deploy/
│   └── deployScript.ts        ← CLI deploy script
├── README.md                  ← This tutorial
└── LICENSE
```

---

## 🔬 Deep Dive: Why This Is Impossible Without GenLayer

Traditional smart contracts (Solidity on Ethereum) cannot:

- Browse the internet
- Call an LLM
- Interpret ambiguous natural language

They solve this with **oracle services** (e.g., Chainlink), which introduce:
- A trusted third party
- Additional fees
- A single point of failure

**GenLayer eliminates the oracle entirely.** The validators *are* the oracle. Each one independently fetches the URL, runs the LLM, and the Equivalence Principle turns their individual results into a single on-chain truth.

```
Traditional Stack:                    GenLayer Stack:
─────────────────                     ─────────────────
Smart Contract                        Intelligent Contract
     │                                        │
     │ needs data                    ┌────────┼────────┐
     ▼                               ▼        ▼        ▼
Oracle Service ← centralized     Val 1    Val 2    Val 3
     │                            fetch    fetch    fetch
     ▼                            LLM      LLM      LLM
External Data                          │
                                Equivalence Principle
                                       │
                                  On-chain truth ✅
```

---

## 🧪 Example Events to Try

Here are real events you can test right now in GenLayer Studio:

**Sports:**
```
question:   "Did Novak Djokovic win the 2024 US Open?"
source_url: "https://en.wikipedia.org/wiki/2024_US_Open_(tennis)"
criteria:   "Djokovic is listed as the men's singles champion."
```

**Finance:**
```
question:   "Is the current Bitcoin price above $50,000 USD?"
source_url: "https://coinmarketcap.com/currencies/bitcoin/"
criteria:   "The price shown for Bitcoin (BTC) is above $50,000."
```

**News:**
```
question:   "Did NASA complete a crewed Moon landing after 2024?"
source_url: "https://en.wikipedia.org/wiki/Artemis_program"
criteria:   "The article mentions a successful crewed lunar landing after 2024."
```

---

## 🔗 Resources

- [GenLayer Documentation](https://docs.genlayer.com)
- [GenLayer Studio](https://studio.genlayer.com)
- [genlayer-js SDK](https://github.com/yeagerai/genlayer-js)
- [GenLayer Boilerplate](https://github.com/genlayerlabs/genlayer-project-boilerplate)
- [GenLayer Discord](https://discord.gg/8Jm4v89VAu)

---

## 📜 License

MIT — fork it, break it, build on it.
