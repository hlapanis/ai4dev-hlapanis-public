"""Διάλεξη 11: ο Κέρβερος ως API συνομιλίας. Κάθε session έχει τη δική του μνήμη.

Στο ch1-struct-data το app.py δέχεται ΕΝΑ email και γυρίζει ΕΝΑ ticket: δεν έχει μνήμη
και δεν τη χρειάζεται. Εδώ ο Διευθυντής και ο Υποδιευθυντής ρωτούν για την ουρά
της ημέρας, άρα ο καθένας χρειάζεται δικό του ιστορικό. Το session_id το ξεχωρίζει.

Χρήση:  uvicorn app_chat:app --reload
        και στον browser: http://127.0.0.1:8000/docs

Στα Windows, αν το Smart App Control μπλοκάρει το uvicorn:
        python -m uvicorn app_chat:app --reload
"""
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from kerberos_memory import MODEL, SYSTEM, ask, window

app = FastAPI(title="Κέρβερος · συνομιλία με μνήμη ανά χρήστη")
sessions = {}

class ChatIn(BaseModel):
    session_id: str
    message: str

class ChatOut(BaseModel):
    answer: str
    input_tokens: int
    cost: float
    messages_in_memory: int

@app.get("/", include_in_schema=False)
def home():
    """Η ρίζα στέλνει στη σελίδα δοκιμών, για να μη βγάζει 404."""
    return RedirectResponse("/docs")

@app.post("/chat", response_model=ChatOut)
def chat(req: ChatIn):
    history = sessions.setdefault(req.session_id, [SYSTEM])
    history.append({"role": "user", "content": req.message})
    answer, numbers, _ = ask(window(history, 10), MODEL, "app_chat")
    history.append({"role": "assistant", "content": answer})
    return ChatOut(answer=answer, input_tokens=numbers["input"], cost=numbers["cost"], messages_in_memory=len(history))
