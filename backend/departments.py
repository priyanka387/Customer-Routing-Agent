"""The 7 departments: name -> email + scope.

Single source of truth for routing. The scopes are also fed to the LLM
in classify_complaint so the model knows what each department covers.
"""

DEPARTMENTS = {
    "Payments & Settlement": {
        "email": "payments@example.com",
        "scope": "failed transfers, refunds, reversals, duplicate charges, debited-but-merchant-not-credited",
    },
    "Technical Support": {
        "email": "technical@example.com",
        "scope": "app errors, API errors, failed webhooks, dashboard bugs, downtime",
    },
    "Account Access": {
        "email": "account@example.com",
        "scope": "login, password reset, OTP, locked accounts, 2FA",
    },
    "Merchant Support": {
        "email": "merchant@example.com",
        "scope": "merchant onboarding, POS, settlement reports, merchant dashboard, payment acceptance",
    },
    "Risk & Security": {
        "email": "risk@example.com",
        "scope": "suspicious transactions, unauthorized debits, suspected fraud, account compromise",
    },
    "Customer Success": {
        "email": "success@example.com",
        "scope": "product questions, how-to, usage guidance, education",
    },
    "General Support": {
        "email": "general@example.com",
        "scope": "unclear, incomplete, or anything that fits nothing else; this is the fallback",
    },
}

# The fallback department used whenever routing is uncertain.
FALLBACK_DEPARTMENT = "General Support"


def get_email(department: str) -> str:
    """Return the department email, falling back to General Support."""
    dept = DEPARTMENTS.get(department, DEPARTMENTS[FALLBACK_DEPARTMENT])
    return dept["email"]


def department_names() -> list[str]:
    return list(DEPARTMENTS.keys())


def scopes_for_prompt() -> str:
    """A readable 'Name: scope' list to drop into the LLM prompt."""
    return "\n".join(f"- {name}: {info['scope']}" for name, info in DEPARTMENTS.items())
