"""Fire 4 sample complaints at the workflow and print each result.

Run from the project root:

    python backend/test_complaints.py

This is a demo/live-talk script: it shows the node trace for each
complaint followed by a clean summary, so an audience can watch the
routing decisions happen in real time.
"""

import os
import sys

from dotenv import load_dotenv

# Make `import backend.*` work when run as `python backend/test_complaints.py`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load GOOGLE_API_KEY before the workflow (and its LLM client) import.
load_dotenv()

from backend.graph import run_workflow  # noqa: E402
from backend.models import ComplaintInput  # noqa: E402

# Each sample: a label + what we expect, so the trace is self-explaining.
SAMPLES = [
    {
        "expect": "Payments & Settlement",
        "complaint": ComplaintInput(
            name="Ada Okafor",
            email="ada@example.com",
            title="Debited but merchant not credited",
            description="I paid for an order and was debited, but the merchant says they never received the money. Ref TXN-4412.",
            reference_id="TXN-4412",
        ),
    },
    {
        "expect": "Risk & Security (needs human review)",
        "complaint": ComplaintInput(
            name="Bola Adeyemi",
            email="bola@example.com",
            title="Unauthorized transactions on my account",
            description="Someone is making transactions I didn't authorize. I think my account has been compromised.",
            reference_id=None,
        ),
    },
    {
        "expect": "Account Access",
        "complaint": ComplaintInput(
            name="Chidi Nwosu",
            email="chidi@example.com",
            title="Can't log in, OTP not arriving",
            description="I'm trying to log in but the OTP code never arrives, so I can't reset my password or get into my account.",
            reference_id=None,
        ),
    },
    {
        "expect": "General Support (fallback)",
        "complaint": ComplaintInput(
            name="Dayo Balogun",
            email="dayo@example.com",
            title="Your app is bad",
            description="your app is bad",
            reference_id=None,
        ),
    },
]

# ANSI helpers for a clean live-talk trace (degrade gracefully if piped).
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
RESET = "\033[0m"


def banner(text: str) -> None:
    line = "─" * 64
    print(f"\n{CYAN}{line}{RESET}")
    print(f"{CYAN}{BOLD}{text}{RESET}")
    print(f"{CYAN}{line}{RESET}")


def summary(idx: int, expect: str, ticket) -> None:
    review = (
        f"{YELLOW}⚠ YES{RESET}" if ticket.needs_human_review else f"{DIM}no{RESET}"
    )
    print(f"\n{BOLD}  RESULT #{idx}{RESET}")
    print(f"    expected   : {expect}")
    print(f"    {GREEN}department : {ticket.department}{RESET}")
    print(f"    ticket id  : {ticket.ticket_id}")
    print(f"    priority   : {ticket.priority}")
    print(f"    type       : {ticket.complaint_type}")
    print(f"    human rev. : {review}")
    print(f"    email sent : {ticket.department_email_sent}")
    print(f"    reason     : {ticket.reason}")
    if ticket.required_information:
        print(f"    needs info : {', '.join(ticket.required_information)}")
    print(f"    {DIM}response   : {ticket.customer_response}{RESET}")


def main() -> None:
    if not os.environ.get("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY is not set — put your key in .env first.")
        sys.exit(1)

    results = []
    for i, sample in enumerate(SAMPLES, start=1):
        banner(f"COMPLAINT #{i}  (expecting: {sample['expect']})")
        ticket = run_workflow(sample["complaint"])
        summary(i, sample["expect"], ticket)
        results.append((sample, ticket))

    # Final scoreboard.
    banner("SUMMARY")
    for i, (sample, ticket) in enumerate(results, start=1):
        flag = "  ⚠ human review" if ticket.needs_human_review else ""
        print(f"  #{i}  {ticket.ticket_id}  ->  {ticket.department}{flag}")
    print()


if __name__ == "__main__":
    main()
