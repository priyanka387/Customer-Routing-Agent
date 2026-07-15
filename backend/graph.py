"""LangGraph wiring.

The workflow is a fixed, inspectable pipeline — NOT an open-ended agent
loop. Nodes run in order, with ONE conditional edge after risk_check that
picks the routing node based on whether human review is needed:

    receive_complaint
        -> classify_complaint   (the only LLM call)
        -> risk_check
        -> (conditional) route_department | route_human_review
        -> create_ticket
        -> send_email
        -> customer_response
        -> END
"""

from langgraph.graph import END, START, StateGraph

from backend.models import ComplaintInput, GraphState, TicketOutput
from backend.nodes import (
    classify_complaint,
    create_ticket,
    customer_response,
    receive_complaint,
    risk_check,
    route_department,
    route_human_review,
    send_email,
)
from backend.storage import init_db


def _needs_review_branch(state: GraphState) -> str:
    """Conditional edge: pick the routing node after risk_check."""
    return "route_human_review" if state.get("needs_human_review") else "route_department"


def build_graph():
    g = StateGraph(GraphState)

    g.add_node("receive_complaint", receive_complaint)
    g.add_node("classify_complaint", classify_complaint)
    g.add_node("risk_check", risk_check)
    g.add_node("route_department", route_department)
    g.add_node("route_human_review", route_human_review)
    g.add_node("create_ticket", create_ticket)
    g.add_node("send_email", send_email)
    g.add_node("customer_response", customer_response)

    g.add_edge(START, "receive_complaint")
    g.add_edge("receive_complaint", "classify_complaint")
    g.add_edge("classify_complaint", "risk_check")

    # The one conditional edge.
    g.add_conditional_edges(
        "risk_check",
        _needs_review_branch,
        {
            "route_department": "route_department",
            "route_human_review": "route_human_review",
        },
    )

    # Both routing branches converge on create_ticket.
    g.add_edge("route_department", "create_ticket")
    g.add_edge("route_human_review", "create_ticket")
    g.add_edge("create_ticket", "send_email")
    g.add_edge("send_email", "customer_response")
    g.add_edge("customer_response", END)

    return g.compile()


# Compile once at import time and make sure the DB table exists.
init_db()
WORKFLOW = build_graph()


def run_workflow(complaint: ComplaintInput) -> TicketOutput:
    """Run the full workflow for one complaint and return the ticket."""
    print(f"\n----- workflow start: {complaint.title!r} -----")
    final = WORKFLOW.invoke({"complaint": complaint})
    print("----- workflow end -----\n")

    return TicketOutput(
        ticket_id=final["ticket_id"],
        department=final["department"],
        priority=final.get("priority", "Medium"),
        complaint_type=final.get("complaint_type", "unknown"),
        reason=final.get("reason", ""),
        required_information=final.get("required_information", []),
        needs_human_review=final.get("needs_human_review", False),
        department_email_sent=final.get("department_email_sent", False),
        customer_response=final.get("customer_response", ""),
    )
