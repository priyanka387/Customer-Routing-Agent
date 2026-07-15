"""The 7 workflow nodes.

Each node takes the GraphState and returns a partial state update.
Every node prints ONE trace line when it runs so the workflow is
visible live in the terminal.

Only classify_complaint calls the LLM. Everything else is plain,
deterministic Python — that's the whole point of the demo.
"""

import os

from langchain_google_genai import ChatGoogleGenerativeAI

from backend.departments import (
    DEPARTMENTS,
    FALLBACK_DEPARTMENT,
    department_names,
    get_email,
    scopes_for_prompt,
)
from backend.email_sender import send_department_email
from backend.models import ComplaintClassification, GraphState
from backend.storage import next_ticket_id, save_ticket

# Keywords that force a Risk & Security escalation regardless of the LLM.
RISK_KEYWORDS = [
    "fraud",
    "unauthorized",
    "unauthorised",
    "hacked",
    "compromise",
    "compromised",
    "stolen",
    "suspicious",
]

CONFIDENCE_FLOOR = 0.5


def _llm():
    """Build the Gemini client. Reads GOOGLE_API_KEY from the environment."""
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        google_api_key=os.environ.get("GOOGLE_API_KEY"),
    )


# 1 -----------------------------------------------------------------------
def receive_complaint(state: GraphState) -> GraphState:
    c = state["complaint"]
    print(f"[receive_complaint] -> {c.title!r} from {c.email}")
    return {}


# 2 -----------------------------------------------------------------------
def classify_complaint(state: GraphState) -> GraphState:
    c = state["complaint"]

    prompt = f"""You are a complaint routing classifier for a payments company.
Read the customer complaint and decide which department should handle it.

Departments and what they cover:
{scopes_for_prompt()}

Rules:
- department MUST be exactly one of: {", ".join(department_names())}
- priority MUST be exactly one of: Low, Medium, High
- confidence is your certainty about the department, from 0.0 to 1.0
- If the complaint is unclear or incomplete, use "{FALLBACK_DEPARTMENT}" with low confidence
- required_information: list what the department still needs to resolve it

Complaint:
Title: {c.title}
Description: {c.description}
Reference ID: {c.reference_id or "(none provided)"}
"""

    model = _llm().with_structured_output(ComplaintClassification)
    result: ComplaintClassification = model.invoke(prompt)

    # Defensive: if the model returns a department name we don't recognise,
    # fall back rather than trusting a hallucinated label downstream.
    department = result.department
    if department not in DEPARTMENTS:
        department = FALLBACK_DEPARTMENT

    print(f"[classify_complaint] -> {department}, {result.priority} (conf {result.confidence:.2f})")

    return {
        "department": department,
        "complaint_type": result.complaint_type,
        "priority": result.priority,
        "confidence": result.confidence,
        "required_information": result.required_information,
        "reason": result.reason,
    }


# 3 -----------------------------------------------------------------------
def risk_check(state: GraphState) -> GraphState:
    department = state["department"]
    confidence = state.get("confidence", 0.0)
    priority = state.get("priority", "Medium")
    needs_human_review = False

    c = state["complaint"]
    text = f"{c.title} {c.description}".lower()
    keyword_hit = any(kw in text for kw in RISK_KEYWORDS)

    # Low confidence -> push to the fallback department.
    if confidence < CONFIDENCE_FLOOR:
        print(f"[risk_check] low confidence {confidence:.2f} -> forcing {FALLBACK_DEPARTMENT}")
        department = FALLBACK_DEPARTMENT

    # Risk department or risk keywords -> escalate hard.
    if department == "Risk & Security" or keyword_hit:
        needs_human_review = True
        priority = "High"
        department = "Risk & Security" if keyword_hit else department
        print(f"[risk_check] risk escalation -> {department}, High, human review")
    else:
        print(f"[risk_check] no escalation -> {department}, {priority}")

    return {
        "department": department,
        "priority": priority,
        "needs_human_review": needs_human_review,
    }


# 4a ----------------------------------------------------------------------
def route_department(state: GraphState) -> GraphState:
    department = state["department"]
    email = get_email(department)
    print(f"[route_department] -> {department} ({email})")
    return {"department_email": email}


# 4b ----------------------------------------------------------------------
def route_human_review(state: GraphState) -> GraphState:
    """Taken instead of route_department when human review is needed.

    Same routing, but logs the hand-off so the trace shows the branch.
    """
    department = state["department"]
    email = get_email(department)
    print(f"[route_human_review] -> {department} ({email}) FLAGGED for human review")
    return {"department_email": email}


# 5 -----------------------------------------------------------------------
def create_ticket(state: GraphState) -> GraphState:
    c = state["complaint"]
    ticket_id = next_ticket_id()

    record = {
        "ticket_id": ticket_id,
        "customer_name": c.name,
        "customer_email": c.email,
        "title": c.title,
        "description": c.description,
        "reference_id": c.reference_id,
        "department": state["department"],
        "complaint_type": state.get("complaint_type"),
        "priority": state.get("priority"),
        "confidence": state.get("confidence"),
        "reason": state.get("reason"),
        "required_information": state.get("required_information", []),
        "needs_human_review": state.get("needs_human_review", False),
        "department_email_sent": False,  # set True after send_email
        "customer_response": None,
    }
    save_ticket(record)

    print(f"[create_ticket] -> {ticket_id} saved")
    return {"ticket_id": ticket_id}


# 6 -----------------------------------------------------------------------
def send_email(state: GraphState) -> GraphState:
    c = state["complaint"]
    ticket = {
        "ticket_id": state["ticket_id"],
        "department": state["department"],
        "priority": state.get("priority"),
        "complaint_type": state.get("complaint_type"),
        "reason": state.get("reason"),
        "required_information": state.get("required_information", []),
        "needs_human_review": state.get("needs_human_review", False),
        "customer_name": c.name,
        "customer_email": c.email,
        "title": c.title,
        "description": c.description,
        "reference_id": c.reference_id,
    }
    sent = send_department_email(state["department"], ticket)
    print(f"[send_email] -> {state['department']} email_sent={sent}")
    return {"department_email_sent": sent}


# 7 -----------------------------------------------------------------------
def customer_response(state: GraphState) -> GraphState:
    c = state["complaint"]
    dept = state["department"]
    tid = state["ticket_id"]

    if state.get("needs_human_review"):
        review_line = (
            " Because this involves a security or risk concern, a specialist "
            "will personally review it as a priority."
        )
    else:
        review_line = ""

    need = state.get("required_information", [])
    need_line = (
        f" To speed things up, please have ready: {', '.join(need)}."
        if need
        else ""
    )

    message = (
        f"Hi {c.name}, thanks for reaching out. We've logged your complaint as "
        f"ticket {tid} and routed it to our {dept} team.{review_line}{need_line} "
        f"You'll hear back from us soon."
    )

    print(f"[customer_response] -> ticket {tid} ready for {c.email}")
    return {"customer_response": message}
