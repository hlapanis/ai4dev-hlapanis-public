"""Ο Κέρβερος ως API. Το ticket γίνεται endpoint του FastAPI.

Χρήση:  uvicorn app:app --reload
        και στον browser: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from kerberos_ticket import Ticket, extract_ticket

app = FastAPI(title="Κέρβερος · Διαλογή αλληλογραφίας σχολικής μονάδας")

class EmailIn(BaseModel):
    text: str

@app.get("/", include_in_schema=False)
def home():
    """Η ρίζα στέλνει στη σελίδα δοκιμών, για να μη βγάζει 404."""
    return RedirectResponse("/docs")

@app.post("/triage", response_model=Ticket)
def make_ticket(email: EmailIn):
    try:
        ticket, _, _ = extract_ticket(email.text)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return ticket
