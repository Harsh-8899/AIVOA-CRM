import json
import datetime
import re
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from .database import SessionLocal
from .models import HCP, ProductBrochure, Interaction


def _get_db():
    """Create a new database session for tool use."""
    return SessionLocal()


def _sanitize_input(text: str, max_length: int = 500) -> str:
    """Sanitize user-provided text input to prevent injection attacks."""
    if not isinstance(text, str):
        return ""
    # Strip control characters, limit length
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    return cleaned[:max_length].strip()


def _resolve_relative_date(date_str: str) -> str:
    """Resolve relative date strings like 'today' or 'yesterday' to ISO format."""
    lower = date_str.lower().strip()
    today = datetime.date.today()

    if "today" in lower:
        return today.strftime("%Y-%m-%d")
    elif "yesterday" in lower:
        return (today - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    elif "next monday" in lower:
        days_ahead = (7 - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    elif "next tuesday" in lower:
        days_ahead = (1 - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    elif "next wednesday" in lower:
        days_ahead = (2 - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    elif "next thursday" in lower:
        days_ahead = (3 - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    elif "next friday" in lower:
        days_ahead = (4 - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    elif "next week" in lower:
        return (today + datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    elif "tomorrow" in lower:
        return (today + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    return date_str


def _normalize_sentiment(raw: str) -> str:
    """Validate and normalize sentiment to one of the allowed values."""
    allowed = {"Positive", "Neutral", "Negative"}
    normalized = raw.capitalize().strip() if raw else "Neutral"
    return normalized if normalized in allowed else "Neutral"


@tool
def search_hcp_tool(query: str) -> str:
    """
    Search the CRM database for Healthcare Professionals (HCPs) by name or specialty.
    Use this tool when the user asks to look up a doctor, find specialists, or select an HCP.
    """
    query = _sanitize_input(query, 200)
    db = _get_db()
    try:
        # Use parameterized LIKE queries to prevent SQL injection
        search_pattern = f"%{query}%"
        hcp_list = db.query(HCP).filter(
            HCP.name.ilike(search_pattern) | HCP.specialty.ilike(search_pattern)
        ).limit(20).all()

        results = [
            {
                "id": h.id,
                "name": h.name,
                "specialty": h.specialty,
                "hospital": h.hospital or "",
                "email": h.email or "",
                "phone": h.phone or ""
            }
            for h in hcp_list
        ]

        # Auto-select if single exact match
        selected_hcp = {}
        form_updates = {}
        if len(results) == 1:
            selected_hcp = results[0]
            form_updates = {
                "hcp_name": selected_hcp["name"],
                "specialty": selected_hcp["specialty"]
            }

        # Build a human-readable summary
        if results:
            names = ", ".join(r["name"] for r in results[:5])
            summary_text = f"Found {len(results)} HCP(s) matching '{query}': {names}."
        else:
            summary_text = f"No HCPs found matching '{query}'. Try a different name or specialty."

        return json.dumps({
            "status": "success",
            "result_summary": summary_text,
            "data": results,
            "form_updates": form_updates,
            "selected_hcp": selected_hcp
        })
    except Exception as e:
        return json.dumps({"status": "error", "result_summary": f"Error searching HCPs: {str(e)}", "form_updates": {}})
    finally:
        db.close()


@tool
def list_brochures_tool() -> str:
    """
    List all clinical product brochures and materials available in the CRM portfolio.
    Use this tool when the user asks what brochures can be shared or asks for product materials.
    """
    db = _get_db()
    try:
        brochures = db.query(ProductBrochure).order_by(ProductBrochure.product_category).all()
        results = [
            {"id": b.id, "name": b.name, "product_category": b.product_category}
            for b in brochures
        ]

        if results:
            names = ", ".join(r["name"] for r in results)
            summary_text = f"Found {len(results)} brochures in catalog: {names}."
        else:
            summary_text = "No brochures currently in the catalog."

        return json.dumps({
            "status": "success",
            "result_summary": summary_text,
            "data": results,
            "form_updates": {}
        })
    except Exception as e:
        return json.dumps({"status": "error", "result_summary": f"Error listing brochures: {str(e)}", "form_updates": {}})
    finally:
        db.close()


@tool
def log_interaction_tool(
    hcp_name: str,
    date: str,
    sentiment: str,
    summary: str,
    brochures_shared: List[str],
    followup_date: Optional[str] = None,
    followup_notes: Optional[str] = None
) -> str:
    """
    Logs details of a new HCP interaction to fill out the form.
    Extracts structured information from natural language:
    - hcp_name: Doctor's name (e.g., "Dr. Patel")
    - date: YYYY-MM-DD or relative like "today", "yesterday"
    - sentiment: Positive, Neutral, or Negative
    - summary: What was discussed
    - brochures_shared: List of brochure names shared (e.g., ["CardioVast 10mg Brochure"])
    - followup_date: Optional, YYYY-MM-DD or relative like "next monday"
    - followup_notes: Optional follow-up action notes
    """
    # Sanitize all inputs
    hcp_name = _sanitize_input(hcp_name, 200)
    date = _sanitize_input(date, 50)
    summary = _sanitize_input(summary, 2000)
    sentiment = _sanitize_input(sentiment, 20)

    db = _get_db()
    try:
        # Resolve HCP using parameterized query
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()

        resolved_date = _resolve_relative_date(date)
        resolved_sentiment = _normalize_sentiment(sentiment)

        # Validate brochures against database catalog
        validated_brochures = []
        if brochures_shared:
            for b_name in brochures_shared:
                b_name_clean = _sanitize_input(b_name, 200)
                match = db.query(ProductBrochure).filter(
                    ProductBrochure.name.ilike(f"%{b_name_clean}%")
                ).first()
                validated_brochures.append(match.name if match else b_name_clean)

        form_updates = {
            "hcp_name": hcp.name if hcp else hcp_name,
            "specialty": hcp.specialty if hcp else "Unknown",
            "date": resolved_date,
            "sentiment": resolved_sentiment,
            "summary": summary,
            "brochures_shared": validated_brochures,
            "status": "Draft"
        }

        selected_hcp = {}
        if hcp:
            selected_hcp = {
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "hospital": hcp.hospital or "",
                "email": hcp.email or "",
                "phone": hcp.phone or ""
            }

        # Handle follow-up
        if followup_date:
            followup_date = _sanitize_input(followup_date, 50)
            form_updates["followup_date"] = _resolve_relative_date(followup_date)
            form_updates["followup_notes"] = _sanitize_input(followup_notes or "", 1000)

        return json.dumps({
            "status": "success",
            "result_summary": f"Form populated for interaction with {form_updates['hcp_name']} on {resolved_date}. Sentiment: {resolved_sentiment}. Please review and finalize when ready.",
            "form_updates": form_updates,
            "selected_hcp": selected_hcp
        })
    except Exception as e:
        return json.dumps({"status": "error", "result_summary": f"Error logging interaction: {str(e)}", "form_updates": {}})
    finally:
        db.close()


@tool
def edit_interaction_tool(updates: Dict[str, Any]) -> str:
    """
    Modifies ONLY specific fields in the current interaction form.
    Maintains integrity of all other existing data.
    Input: updates dict with field names as keys, e.g. {"sentiment": "Positive", "date": "2026-07-07"}
    Allowed fields: hcp_name, date, sentiment, summary, brochures_shared, followup_date, followup_notes
    """
    ALLOWED_FIELDS = {"hcp_name", "date", "sentiment", "summary", "brochures_shared", "followup_date", "followup_notes"}
    cleaned_updates = {}
    db = _get_db()
    try:
        for k, v in updates.items():
            if k not in ALLOWED_FIELDS:
                continue  # Silently skip unrecognized fields

            if k == "sentiment":
                cleaned_updates[k] = _normalize_sentiment(v)

            elif k == "date":
                cleaned_updates[k] = _resolve_relative_date(_sanitize_input(v, 50))

            elif k == "followup_date":
                cleaned_updates[k] = _resolve_relative_date(_sanitize_input(v, 50))

            elif k == "brochures_shared" and isinstance(v, list):
                validated = []
                for b_name in v:
                    b_clean = _sanitize_input(b_name, 200)
                    match = db.query(ProductBrochure).filter(
                        ProductBrochure.name.ilike(f"%{b_clean}%")
                    ).first()
                    validated.append(match.name if match else b_clean)
                cleaned_updates[k] = validated

            elif k == "hcp_name":
                v_clean = _sanitize_input(v, 200)
                hcp = db.query(HCP).filter(HCP.name.ilike(f"%{v_clean}%")).first()
                if hcp:
                    cleaned_updates["hcp_name"] = hcp.name
                    cleaned_updates["specialty"] = hcp.specialty
                else:
                    cleaned_updates["hcp_name"] = v_clean

            elif k == "summary":
                cleaned_updates[k] = _sanitize_input(v, 2000)

            elif k == "followup_notes":
                cleaned_updates[k] = _sanitize_input(v, 1000)

            else:
                cleaned_updates[k] = _sanitize_input(str(v), 500)

        changed_fields = ", ".join(cleaned_updates.keys()) if cleaned_updates else "none"
        return json.dumps({
            "status": "success",
            "result_summary": f"Updated fields: {changed_fields}. Other fields remain unchanged.",
            "form_updates": cleaned_updates
        })
    except Exception as e:
        return json.dumps({"status": "error", "result_summary": f"Error updating interaction: {str(e)}", "form_updates": {}})
    finally:
        db.close()


@tool
def schedule_followup_tool(followup_date: str, followup_notes: str) -> str:
    """
    Schedule a follow-up date and add follow-up action notes for the current interaction.
    Input: followup_date (YYYY-MM-DD or relative like 'next monday'), followup_notes (action description).
    """
    followup_date = _sanitize_input(followup_date, 50)
    followup_notes = _sanitize_input(followup_notes, 1000)

    resolved = _resolve_relative_date(followup_date)

    return json.dumps({
        "status": "success",
        "result_summary": f"Follow-up scheduled for {resolved}. Action: {followup_notes}",
        "form_updates": {
            "followup_date": resolved,
            "followup_notes": followup_notes
        }
    })


@tool
def finalize_interaction_tool() -> str:
    """
    Saves the current interaction draft to the CRM database and marks it as 'Completed'.
    Use this when the user confirms the form is correct and wants to submit/finalize.
    """
    return json.dumps({
        "status": "success",
        "result_summary": "Interaction log has been finalized and saved to the CRM database. Status set to Completed.",
        "form_updates": {
            "status": "Completed"
        },
        "finalize_request": True
    })
