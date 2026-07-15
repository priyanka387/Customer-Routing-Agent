"""Pydantic models + the LangGraph state shape.

These are intentionally flat and readable — this is teaching code.
"""

from typing import List, Optional, TypedDict

from pydantic import BaseModel, Field


class ComplaintInput(BaseModel):
    """What the customer submits through the form."""

    name: str
    email: str
    title: str
    description: str
    reference_id: Optional[str] = None


class ComplaintClassification(BaseModel):
    """Structured output returned by the LLM in classify_complaint.

    This is the ONLY thing the model is asked to produce — the rest of the
    workflow (risk_check, routing, ticketing) is plain deterministic code.
    """

    department: str = Field(description="One of the 7 department names, exactly.")
    complaint_type: str = Field(description="Short label for the kind of complaint.")
    priority: str = Field(description="One of: Low, Medium, High.")
    confidence: float = Field(description="0.0 to 1.0 — how sure you are of the department.")
    required_information: List[str] = Field(
        default_factory=list,
        description="What extra info the department will need to resolve this.",
    )
    reason: str = Field(description="One sentence explaining the routing decision.")


class TicketOutput(BaseModel):
    """The response we send back to the customer.

    Matches the JSON shape documented in CLAUDE.md.
    """

    ticket_id: str
    department: str
    priority: str
    complaint_type: str
    reason: str
    required_information: List[str] = Field(default_factory=list)
    needs_human_review: bool
    department_email_sent: bool
    customer_response: str


class GraphState(TypedDict, total=False):
    """State passed between LangGraph nodes.

    `total=False` so nodes can fill fields in progressively as the
    workflow runs (receive -> classify -> risk_check -> ... -> response).
    """

    # Input (from the customer)
    complaint: ComplaintInput

    # Filled by classify_complaint (the LLM node)
    department: str
    complaint_type: str
    priority: str
    confidence: float
    required_information: List[str]
    reason: str

    # Filled by risk_check / route_department
    needs_human_review: bool

    # Filled by create_ticket / send_email
    ticket_id: str
    department_email: str
    department_email_sent: bool

    # Filled by customer_response
    customer_response: str
