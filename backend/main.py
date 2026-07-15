"""FastAPI app.

POST /tickets runs the real LangGraph workflow (classify -> risk_check ->
route -> create -> email -> respond) and returns the resulting ticket.
"""

from dotenv import load_dotenv

# Load .env (GOOGLE_API_KEY) before anything imports the LLM client.
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.graph import run_workflow
from backend.models import ComplaintInput, TicketOutput

app = FastAPI(title="Customer Complaint Routing Agent")

# CORS open to all origins so the static index.html (opened from disk or
# any local server) can call the API during the demo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/tickets", response_model=TicketOutput)
def create_ticket(complaint: ComplaintInput) -> TicketOutput:
    try:
        return run_workflow(complaint)
    except Exception as exc:  # surface workflow/LLM errors to the client
        print(f"[/tickets] workflow error: {exc!r}")
        raise HTTPException(status_code=500, detail=f"Workflow failed: {exc}")
