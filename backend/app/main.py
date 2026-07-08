import os
import json
import logging
from enum import Enum
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Any, Optional
from langchain_core.messages import HumanMessage, AIMessage
from sqlalchemy.orm import Session

from .database import engine, get_db, Base
from .models import HCP, ProductBrochure, Interaction
from .agent import graph

# Load .env
load_dotenv()

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ensure tables are created on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-First CRM HCP API",
    description="LangGraph-powered CRM backend for Healthcare Professional interactions",
    version="1.0.0",
)

# ──────────────────────────────────────────────
# CORS Configuration — restricted to known origins
# ──────────────────────────────────────────────
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


# ──────────────────────────────────────────────
# Global Exception Handler
# ──────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


# ──────────────────────────────────────────────
# Pydantic Models with Validation
# ──────────────────────────────────────────────
class MessageRole(str, Enum):
    user = "user"
    assistant = "assistant"


class ChatMessage(BaseModel):
    role: MessageRole
    content: str = Field(..., min_length=1, max_length=5000)


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., min_length=1, max_length=50)
    form_state: Dict[str, Any] = Field(default_factory=dict)
    selected_hcp: Dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    message: str
    form_state: Dict[str, Any]
    selected_hcp: Dict[str, Any]
    tool_calls_made: List[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# API Endpoints
# ──────────────────────────────────────────────
@app.get("/api/health")
def health_check():
    """Health check endpoint for monitoring."""
    api_key = os.getenv("GROQ_API_KEY", "")
    return {
        "status": "healthy",
        "groq_configured": bool(api_key and api_key != "your_groq_api_key_here"),
        "database": "connected"
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    """Process a chat message through the LangGraph agent."""
    try:
        # Convert validated messages to LangChain format
        langchain_messages = []
        for msg in request.messages:
            if msg.role == MessageRole.user:
                langchain_messages.append(HumanMessage(content=msg.content))
            elif msg.role == MessageRole.assistant:
                langchain_messages.append(AIMessage(content=msg.content))

        # Initialize default form state
        form_state = request.form_state or {
            "hcp_name": "",
            "specialty": "",
            "date": "",
            "sentiment": "Neutral",
            "summary": "",
            "brochures_shared": [],
            "followup_date": "",
            "followup_notes": "",
            "status": "Draft",
        }

        # Invoke the LangGraph agent
        result = graph.invoke(
            {
                "messages": langchain_messages,
                "form_state": form_state,
                "selected_hcp": request.selected_hcp or {},
            },
            config={"recursion_limit": 25},
        )

        # Extract the final conversational AI message (skip tool messages)
        final_message = ""
        tool_calls_made = []
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage):
                if msg.tool_calls:
                    tool_calls_made.extend([tc["name"] for tc in msg.tool_calls])
                elif not final_message:
                    final_message = msg.content

        if not final_message and result["messages"]:
            final_message = result["messages"][-1].content

        # Deduplicate tool names
        tool_calls_made = list(dict.fromkeys(tool_calls_made))

        return ChatResponse(
            message=final_message or "I processed your request. The form has been updated.",
            form_state=result.get("form_state", form_state),
            selected_hcp=result.get("selected_hcp", request.selected_hcp or {}),
            tool_calls_made=tool_calls_made,
        )

    except Exception as e:
        logger.error(f"Chat endpoint error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat: {str(e)}"
        )


@app.get("/api/hcps")
def get_hcps(db: Session = Depends(get_db)):
    """Get all Healthcare Professionals from the CRM database."""
    hcps = db.query(HCP).order_by(HCP.name).all()
    return [
        {
            "id": h.id,
            "name": h.name,
            "specialty": h.specialty,
            "hospital": h.hospital or "",
            "email": h.email or "",
            "phone": h.phone or "",
        }
        for h in hcps
    ]


@app.get("/api/brochures")
def get_brochures(db: Session = Depends(get_db)):
    """Get all product brochures from the CRM catalog."""
    brochures = db.query(ProductBrochure).order_by(ProductBrochure.name).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "product_category": b.product_category,
        }
        for b in brochures
    ]


@app.get("/api/interactions")
def get_interactions(db: Session = Depends(get_db)):
    """Get all logged interactions, most recent first."""
    interactions = db.query(Interaction).order_by(Interaction.date.desc()).all()
    results = []
    for item in interactions:
        brochures = []
        if item.brochures_shared:
            try:
                brochures = json.loads(item.brochures_shared)
            except (json.JSONDecodeError, TypeError):
                brochures = [item.brochures_shared]

        results.append({
            "id": item.id,
            "hcp_name": item.hcp.name if item.hcp else "Unknown",
            "specialty": item.hcp.specialty if item.hcp else "Unknown",
            "date": item.date.strftime("%Y-%m-%d") if item.date else "",
            "sentiment": item.sentiment or "Neutral",
            "summary": item.summary or "",
            "brochures_shared": brochures,
            "followup_date": item.followup_date.strftime("%Y-%m-%d") if item.followup_date else "",
            "followup_notes": item.followup_notes or "",
            "status": item.status or "Draft",
        })
    return results


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
