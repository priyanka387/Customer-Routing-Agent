"""Mock email sender.

In a real system this would hit an email provider. Here it just
pretty-prints the payload to the console and reports success, so the
demo shows *what would be sent* without needing real infrastructure.
"""

import json

from backend.departments import get_email


def send_department_email(department: str, ticket: dict) -> bool:
    """Pretty-print the email that would go to the department. Always True."""
    to_email = get_email(department)

    payload = {
        "to": to_email,
        "subject": f"[{ticket.get('priority', 'Medium')}] New ticket {ticket.get('ticket_id', '?')} - {department}",
        "body": {
            "ticket_id": ticket.get("ticket_id"),
            "department": department,
            "priority": ticket.get("priority"),
            "complaint_type": ticket.get("complaint_type"),
            "reason": ticket.get("reason"),
            "required_information": ticket.get("required_information", []),
            "needs_human_review": ticket.get("needs_human_review", False),
            "customer_name": ticket.get("customer_name"),
            "customer_email": ticket.get("customer_email"),
            "title": ticket.get("title"),
            "description": ticket.get("description"),
            "reference_id": ticket.get("reference_id"),
        },
    }

    print("\n" + "=" * 60)
    print(f"📧  MOCK EMAIL -> {to_email}")
    print("=" * 60)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print("=" * 60 + "\n")

    return True
