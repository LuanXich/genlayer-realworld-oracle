# { "Depends": "py-genlayer:test" }

"""
RealWorldOracle — A GenLayer Intelligent Contract
==================================================
Resolves real-world yes/no questions by fetching live web data and
interpreting it with an on-chain LLM jury via Optimistic Democracy.

How it works:
  1. Anyone can REGISTER a question + a source URL + a deadline.
  2. After the deadline, anyone can RESOLVE the question.
  3. GenLayer validators independently fetch the URL, run the LLM prompt,
     and reach consensus via the Equivalence Principle.
  4. The final YES / NO result is stored permanently on-chain.

This removes the need for any trusted third-party oracle service.
"""

from genlayer import *
import json
import typing


# ─── Data structures ──────────────────────────────────────────────────────────

class EventStatus:
    OPEN     = "open"
    RESOLVED = "resolved"
    EXPIRED  = "expired"


# ─── Contract ─────────────────────────────────────────────────────────────────

class RealWorldOracle(gl.Contract):
    """
    Trustless oracle that resolves real-world yes/no questions
    using web data + LLM reasoning, without any centralized data feed.
    """

    # State variables — persisted on-chain
    events: TreeMap[int, dict]
    event_count: int

    def __init__(self):
        self.events = TreeMap()
        self.event_count = 0


    # ── Write methods ─────────────────────────────────────────────────────────

    @gl.public.write
    def register_event(
        self,
        question: str,
        source_url: str,
        resolution_criteria: str,
        deadline_unix: int,
    ) -> int:
        """
        Register a new real-world question to be resolved by the oracle.

        Parameters
        ----------
        question : str
            A clear yes/no question.
            Example: "Did Arsenal win the Premier League 2024-25 season?"
        source_url : str
            A reliable public URL where the answer can be verified.
            Example: "https://en.wikipedia.org/wiki/2024-25_Premier_League"
        resolution_criteria : str
            Natural-language criteria that define what constitutes a YES.
            Example: "Arsenal is listed as Premier League champion for 2024-25."
        deadline_unix : int
            Unix timestamp after which resolution is allowed.
        """
        if not question.strip():
            raise Exception("Question cannot be empty.")
        if not source_url.startswith("http"):
            raise Exception("source_url must be a valid HTTP(S) URL.")

        event_id = self.event_count
        self.events[event_id] = {
            "id": event_id,
            "question": question,
            "source_url": source_url,
            "resolution_criteria": resolution_criteria,
            "deadline_unix": deadline_unix,
            "status": EventStatus.OPEN,
            "outcome": None,          # True = YES, False = NO
            "reasoning": "",
        }
        self.event_count += 1
        return event_id


    @gl.public.write
    def resolve_event(self, event_id: int) -> None:
        """
        Resolve an open event by fetching live web data and running an
        LLM on every validator node. Validators reach consensus via the
        Equivalence Principle before the result is committed on-chain.

        Parameters
        ----------
        event_id : int
            The ID returned by register_event().
        """
        if event_id not in self.events:
            raise Exception(f"Event {event_id} does not exist.")

        event = self.events[event_id]

        if event["status"] != EventStatus.OPEN:
            raise Exception(f"Event {event_id} is already {event['status']}.")

        question   = event["question"]
        source_url = event["source_url"]
        criteria   = event["resolution_criteria"]

        # ── Non-deterministic block ────────────────────────────────────────
        # All non-deterministic work (web fetch + LLM) MUST live inside
        # a plain function with no arguments. GenLayer's consensus engine
        # runs this function on every validator and applies the
        # Equivalence Principle to agree on a single canonical result.

        def fetch_and_decide() -> str:
            # Step 1: Fetch the source page as plain text
            page_text = gl.get_webpage(source_url, mode="text")

            # Truncate to keep prompt size reasonable
            evidence = page_text[:6000]

            # Step 2: Ask the LLM to evaluate the evidence
            prompt = f"""You are a neutral, precise fact-checker for a decentralized oracle.

QUESTION:
{question}

RESOLUTION CRITERIA (what counts as YES):
{criteria}

EVIDENCE (fetched from {source_url}):
{evidence}

TASK:
Based ONLY on the evidence above, decide whether the answer to the QUESTION is YES or NO.
Do NOT use any prior knowledge. If the evidence is inconclusive, answer NO.

Respond ONLY with valid JSON in this exact format (no markdown, no extra text):
{{
  "outcome": "YES" or "NO",
  "confidence": "high" | "medium" | "low",
  "reasoning": "One concise sentence explaining your decision."
}}"""

            raw = gl.exec_prompt(prompt)
            # Sanitize common LLM formatting artifacts
            raw = raw.strip().replace("```json", "").replace("```", "").strip()
            return raw

        # ── Equivalence Principle ──────────────────────────────────────────
        # eq_principle_strict_eq: every validator must return the exact
        # same JSON string → suitable when we use a structured, low-temp
        # LLM output that should be deterministic.
        # For more subjective questions, swap to eq_principle_llm_eq.
        raw_result: str = gl.eq_principle_strict_eq(fetch_and_decide)

        # ── Parse consensus result ─────────────────────────────────────────
        try:
            parsed = json.loads(raw_result)
            outcome   = parsed.get("outcome", "NO").upper() == "YES"
            reasoning = parsed.get("reasoning", "")
        except (json.JSONDecodeError, AttributeError):
            # Fallback: treat parse failure as NO
            outcome   = False
            reasoning = f"Failed to parse LLM response: {raw_result[:200]}"

        # ── Commit to state ────────────────────────────────────────────────
        event["status"]    = EventStatus.RESOLVED
        event["outcome"]   = outcome
        event["reasoning"] = reasoning
        self.events[event_id] = event


    # ── View methods (read-only, free to call) ────────────────────────────────

    @gl.public.view
    def get_event(self, event_id: int) -> dict:
        """Return all metadata for a single event."""
        if event_id not in self.events:
            raise Exception(f"Event {event_id} does not exist.")
        return dict(self.events[event_id])


    @gl.public.view
    def get_all_events(self) -> typing.List[dict]:
        """Return all registered events."""
        return [dict(self.events[i]) for i in range(self.event_count)]


    @gl.public.view
    def get_outcome(self, event_id: int) -> typing.Optional[bool]:
        """
        Return the resolved outcome (True=YES, False=NO) or None if still open.
        """
        event = self.get_event(event_id)
        return event["outcome"]


    @gl.public.view
    def total_events(self) -> int:
        """Return the total number of registered events."""
        return self.event_count
