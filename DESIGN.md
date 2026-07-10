# AI-First CRM — HCP Module: Log Interaction Screen

## 1. Screen Overview

The Log Interaction screen offers two entry points into the same underlying
record, and the same LangGraph agent backs both:

- **Structured Form** — the traditional field-by-field CRM form (HCP name,
  date/time, attendees, topics, materials/samples, sentiment, outcomes,
  follow-ups). Best when a rep wants precise, checkbox-level control.
- **Conversational** — a free-text box or the persistent AI Assistant side
  panel where a rep types or dictates the whole visit in plain language
  ("Met Dr. Sharma, discussed OncoBoost Phase III, positive, shared the
  deck, follow up in two weeks"). The agent parses this into the same
  structured record.

Both paths write to the identical `Interaction` schema, so reporting,
search, and downstream analytics never need to know which UI a rep used.

## 2. Role of the LangGraph Agent

The LangGraph agent is the single reasoning layer that mediates between a
rep's unstructured intent (typed text, dictated voice notes, follow-up
corrections) and the CRM's structured data model. Concretely, it:

- **Interprets intent** — decides whether a message is a new interaction to
  log, an edit to an existing one, a question ("what did I discuss with Dr.
  Sharma last time?"), or a request to plan a follow-up.
- **Orchestrates tools rather than guessing** — instead of hallucinating an
  HCP ID or outcome, it calls `search_hcp`, `log_interaction`, etc., so
  every write is grounded in a real DB operation with a real return value
  the agent can react to.
- **Handles disambiguation** — if an HCP name or material title is
  ambiguous, the agent pauses and asks a clarifying question rather than
  guessing, using `search_hcp` / `search_materials_samples` results.
- **Keeps a compliance trail** — every AI-driven change goes through
  `edit_interaction`, which writes an `AuditLog` row (old value, new value,
  actor), which matters heavily in a regulated pharma context where an
  interaction log can be reviewed by compliance.
- **Closes the loop with proactive suggestions** — after logging, it can
  call `suggest_followups` and surface 2-4 concrete next steps as
  tappable chips in the UI (see the "AI Suggested Follow-ups" list under
  Follow-up Actions in the form), but never auto-schedules anything without
  explicit rep confirmation — a deliberate guardrail so the agent assists
  rather than acts unilaterally on the rep's calendar or CRM record.

Architecturally this is a standard LangGraph ReAct loop: an `agent` node
(llama-3.3-70b-versatile, chosen for stronger multi-step reasoning and tool
routing) decides what to do next; a `tools` node executes whichever tools
were requested and feeds results back; the loop continues until the agent
responds with plain text instead of a tool call. A separate, smaller model
(gemma2-9b-it) is used *inside* individual tools for narrow extraction and
summarization tasks, since those are cheaper, higher-volume calls that
don't need full agentic reasoning.

## 3. The Agent's Tools

| # | Tool | Purpose |
|---|------|---------|
| 1 | `log_interaction` | Create a new interaction from free text |
| 2 | `edit_interaction` | Modify a field on an already-logged interaction |
| 3 | `search_hcp` | Resolve/disambiguate an HCP by name, specialty, or hospital |
| 4 | `search_materials_samples` | Resolve informal references to marketing materials or samples |
| 5 | `suggest_followups` | Propose next steps based on a logged interaction |
| 6 | `schedule_followup_meeting` | Commit a confirmed follow-up reminder tied to an HCP |

### 3.1 `log_interaction` — capturing interaction data

**Input:** `raw_text` (the rep's free-text description), `hcp_name`.

**How it works:**
1. The raw text is sent to the extraction LLM (gemma2-9b-it) with a prompt
   that requests strict JSON containing `topics_discussed`, `outcomes`,
   `follow_up_actions`, `sentiment` (positive/neutral/negative), and
   `interaction_type`. Using a small, deterministic-temperature model here
   keeps this a cheap, high-volume operation rather than a full agent turn.
2. **Entity resolution:** the tool looks up the HCP by name; if no match
   exists, it creates a new minimal `HCP` record rather than failing, since
   reps shouldn't be blocked from logging a visit just because a doctor
   isn't in the system yet.
3. **Structured write:** a new `Interaction` row is created with the
   extracted fields, plus `raw_source_text` (the original note, kept for
   audit and so the extraction can be redone if the model output looks
   wrong) and `source_channel = "chat"` to distinguish it from
   form-originated rows.
4. The tool returns the created interaction's ID and the extracted JSON so
   the agent can summarize back to the rep ("Logged: met Dr. Sharma,
   positive sentiment, shared OncoBoost deck — anything to correct?") and,
   on the frontend, `hydrateFromAgentDraft` can pre-fill the structured
   form so the rep can visually confirm what was captured.

### 3.2 `edit_interaction` — modifying logged data

**Input:** `interaction_id`, `field`, `new_value`, `changed_by`.

**How it works:**
1. Loads the interaction by ID and validates the field exists on the model
   (`topics_discussed`, `outcomes`, `follow_up_actions`, `sentiment`,
   `interaction_date`) — this whitelist-by-model-attribute approach avoids
   accepting arbitrary/unsafe field names from the LLM.
2. Before overwriting, the old value is captured.
3. The field is updated and `updated_at` is bumped.
4. An `AuditLog` row is written with `field_changed`, `old_value`,
   `new_value`, and `changed_by` (either a user ID for manual edits or
   `"ai_agent"` for agent-driven ones) — this is the compliance trail a
   pharma CRM needs, since interaction logs are often subject to review.
5. Returns a confirmation the agent relays back conversationally
   ("Updated sentiment to positive.").

This tool is what makes corrections natural in the chat interface — a rep
can say "actually make that neutral, not positive" immediately after
logging, and the agent resolves that to a single `edit_interaction` call
against the interaction it just created, using conversation context to
know which `interaction_id` to target.

### 3.3 Supporting tools

- **`search_hcp`** exists because pharma sales territories often have HCPs
  with similar or duplicate names across hospitals; the agent uses this to
  disambiguate before writing rather than guessing an HCP ID.
- **`search_materials_samples`** resolves informal references ("the usual
  brochure", "the OncoBoost deck") against the actual materials/samples
  catalog, so `Materials Shared` / `Samples Distributed` in the record
  point to real catalog entries rather than free text.
- **`suggest_followups`** is intentionally read-only/advisory — it proposes
  actions but does not commit them, mirroring the "AI Suggested
  Follow-ups" chips shown in the mockup, which the rep taps to accept.
- **`schedule_followup_meeting`** is the confirmed-write counterpart: it's
  only called once the rep has explicitly agreed to a suggested follow-up,
  keeping a clear boundary between the agent *proposing* and the agent
  *acting*.

## 4. Data Model Notes

- `Interaction.source_channel` (`form` | `chat` | `voice`) preserves how a
  record was created without affecting downstream reporting.
- `Interaction.raw_source_text` retains the original free text behind any
  AI-extracted record, so a human can always re-verify what the model saw.
- `AuditLog` is append-only and keyed by `interaction_id`, so a full edit
  history — human or AI — is reconstructable for any interaction.

## 5. Tech Stack Mapping

| Layer | Choice | Notes |
|---|---|---|
| Frontend | React + Redux Toolkit | `interactionSlice` owns form state + save status; `chatSlice` owns the assistant thread |
| Backend | FastAPI | `/api/interactions` (CRUD) and `/api/chat` (agent turn) |
| Agent | LangGraph | ReAct-style `agent` ⇄ `tools` loop, `ToolNode` from `langgraph.prebuilt` |
| LLMs | Groq: `llama-3.3-70b-versatile` (agent reasoning), `gemma2-9b-it` (extraction/summarization) | via `langchain-groq` |
| Database | Postgres or MySQL | SQLAlchemy models, swap via `DATABASE_URL` scheme |
| Font | Inter | Loaded via Google Fonts in `index.html` |
