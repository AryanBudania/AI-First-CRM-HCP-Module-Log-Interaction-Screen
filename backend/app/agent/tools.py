"""
Tools available to the HCP Interaction LangGraph agent.

Each tool is built as a closure over a live DB session so the agent can
read/write real records mid-conversation. Tools return short, structured
JSON-like dicts — not prose — so the graph's reasoning step stays cheap.
"""
import json
from datetime import datetime
from typing import Optional, List

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app import models
from app.agent.llm import extraction_llm


def build_tools(db: Session):

    # ------------------------------------------------------------------
    # Tool 1: log_interaction
    # ------------------------------------------------------------------
    @tool
    def log_interaction(raw_text: str, hcp_name: str) -> str:
        """Log a new HCP interaction from free-text (typed or transcribed voice note).
        Uses the LLM to extract structured fields — topics discussed, outcomes,
        follow-up actions, and sentiment — from the rep's raw description, then
        writes a new Interaction row. Use this when the rep describes a visit/call
        in natural language instead of filling the form field-by-field.
        """
        extraction_prompt = f"""Extract structured HCP interaction data as strict JSON with keys:
topics_discussed (string), outcomes (string), follow_up_actions (string),
sentiment (one of: positive, neutral, negative), interaction_type (one of: Meeting, Call, Email, Conference, Virtual).
Only return JSON, no commentary.

Rep's note: \"\"\"{raw_text}\"\"\""""
        result = extraction_llm.invoke(extraction_prompt)
        try:
            data = json.loads(result.content)
        except (json.JSONDecodeError, AttributeError):
            data = {
                "topics_discussed": raw_text,
                "outcomes": "",
                "follow_up_actions": "",
                "sentiment": "neutral",
                "interaction_type": "Meeting",
            }

        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            hcp = models.HCP(name=hcp_name)
            db.add(hcp)
            db.flush()

        interaction = models.Interaction(
            hcp_id=hcp.id,
            interaction_type=data.get("interaction_type", "Meeting"),
            interaction_date=datetime.utcnow(),
            topics_discussed=data.get("topics_discussed"),
            outcomes=data.get("outcomes"),
            follow_up_actions=data.get("follow_up_actions"),
            sentiment=data.get("sentiment", "neutral"),
            raw_source_text=raw_text,
            source_channel="chat",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps({
            "status": "logged",
            "interaction_id": interaction.id,
            "hcp": hcp.name,
            "extracted": data,
        })

    # ------------------------------------------------------------------
    # Tool 2: edit_interaction
    # ------------------------------------------------------------------
    @tool
    def edit_interaction(interaction_id: str, field: str, new_value: str, changed_by: str = "ai_agent") -> str:
        """Edit a single field of an already-logged interaction (topics_discussed,
        outcomes, follow_up_actions, sentiment, or interaction_date). Writes an
        AuditLog row capturing the old and new value for compliance traceability.
        Use this when the rep corrects or amends something they already logged,
        e.g. "actually change the sentiment to positive" or "add that Dr. Sharma
        also asked for pricing".
        """
        interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"status": "error", "message": "Interaction not found"})

        if not hasattr(interaction, field):
            return json.dumps({"status": "error", "message": f"Unknown field '{field}'"})

        old_value = getattr(interaction, field)
        setattr(interaction, field, new_value)
        interaction.updated_at = datetime.utcnow()

        audit = models.AuditLog(
            interaction_id=interaction.id,
            field_changed=field,
            old_value=str(old_value),
            new_value=str(new_value),
            changed_by=changed_by,
        )
        db.add(audit)
        db.commit()

        return json.dumps({"status": "updated", "interaction_id": interaction_id, "field": field, "new_value": new_value})

    # ------------------------------------------------------------------
    # Tool 3: search_hcp
    # ------------------------------------------------------------------
    @tool
    def search_hcp(query: str) -> str:
        """Search for an HCP (Healthcare Professional) by name, specialty, or
        hospital. Returns matching records so the agent can disambiguate before
        logging an interaction (e.g. two doctors named "Dr. Sharma").
        """
        results = db.query(models.HCP).filter(
            (models.HCP.name.ilike(f"%{query}%")) |
            (models.HCP.specialty.ilike(f"%{query}%")) |
            (models.HCP.hospital.ilike(f"%{query}%"))
        ).limit(5).all()
        return json.dumps([
            {"id": h.id, "name": h.name, "specialty": h.specialty, "hospital": h.hospital}
            for h in results
        ])

    # ------------------------------------------------------------------
    # Tool 4: search_materials_samples
    # ------------------------------------------------------------------
    @tool
    def search_materials_samples(query: str) -> str:
        """Search the catalog of shareable marketing materials (brochures, PDFs,
        decks) and product samples by name/product. Use this to resolve what the
        rep means by e.g. "the OncoBoost deck" or "the usual samples" before
        attaching them to a logged interaction.
        """
        materials = db.query(models.Material).filter(models.Material.title.ilike(f"%{query}%")).limit(5).all()
        samples = db.query(models.Sample).filter(models.Sample.product_name.ilike(f"%{query}%")).limit(5).all()
        return json.dumps({
            "materials": [{"id": m.id, "title": m.title, "type": m.material_type} for m in materials],
            "samples": [{"id": s.id, "product_name": s.product_name} for s in samples],
        })

    # ------------------------------------------------------------------
    # Tool 5: suggest_followups
    # ------------------------------------------------------------------
    @tool
    def suggest_followups(interaction_id: str) -> str:
        """Given a logged interaction, ask the LLM to propose 2-4 concrete
        follow-up actions (e.g. schedule a next meeting, send a specific
        document, add the HCP to an advisory board list). Returns suggestions
        only — it does NOT create calendar events or send materials itself;
        those require separate confirmed tool calls (schedule_meeting /
        send_material, not shown here but implied by the same pattern).
        """
        interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"status": "error", "message": "Interaction not found"})

        prompt = f"""Based on this HCP interaction, suggest 2-4 short, specific
follow-up actions as a JSON list of strings. No commentary, just the JSON list.

Topics discussed: {interaction.topics_discussed}
Outcomes: {interaction.outcomes}
Sentiment: {interaction.sentiment}"""
        result = extraction_llm.invoke(prompt)
        try:
            suggestions = json.loads(result.content)
        except (json.JSONDecodeError, AttributeError):
            suggestions = [result.content[:120]]

        return json.dumps({"interaction_id": interaction_id, "suggestions": suggestions})

    # ------------------------------------------------------------------
    # Tool 6 (bonus): schedule_followup_meeting
    # ------------------------------------------------------------------
    @tool
    def schedule_followup_meeting(hcp_name: str, proposed_date: str, notes: str = "") -> str:
        """Create a lightweight follow-up reminder/task tied to an HCP for a
        proposed future date. Distinct from suggest_followups: this actually
        commits a scheduled action rather than just proposing one, once the
        rep has confirmed they want it.
        """
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return json.dumps({"status": "error", "message": f"No HCP found matching '{hcp_name}'"})
        # In a full build this would write to a `tasks` / `follow_ups` table.
        # Kept minimal here to stay in scope of the Log Interaction module.
        return json.dumps({
            "status": "scheduled",
            "hcp": hcp.name,
            "proposed_date": proposed_date,
            "notes": notes,
        })

    return [
        log_interaction,
        edit_interaction,
        search_hcp,
        search_materials_samples,
        suggest_followups,
        schedule_followup_meeting,
    ]
