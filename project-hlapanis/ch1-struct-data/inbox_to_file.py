"""Ίδιο με το inbox.py, αλλά κρατά και αρχείο με την ουρά εργασιών.

Ό,τι βλέπεις στην οθόνη γράφεται ταυτόχρονα στο
results/results_inbox_[ΗΜΕΡΟΜΗΝΙΑ].txt

Χρήση:  python inbox_to_file.py
        python inbox_to_file.py --local
"""
import atexit
import glob
import os
import sys
import time
from datetime import datetime
from kerberos_ticket import extract_ticket


class Tee:
    """Ό,τι τυπώνεται πάει και στην οθόνη και στο αρχείο."""

    def __init__(self, screen, handle):
        self.screen = screen
        self.handle = handle

    def write(self, data):
        try:
            self.screen.write(data)
        except UnicodeEncodeError:
            # Η κονσόλα των Windows μπορεί να μη δέχεται ελληνικά.
            # Χαλάει μόνο η εμφάνιση· το αρχείο γράφεται πάντα σωστά.
            self.screen.write(data.encode("ascii", "replace").decode("ascii"))
        self.handle.write(data)
        return len(data)

    def flush(self):
        self.screen.flush()
        self.handle.flush()


def output_path(prefix):
    """results/<prefix>_ΕΕΕΕ-ΜΜ-ΗΗ.txt, δίπλα στο script.

    Δεύτερη εκτέλεση την ίδια μέρα παίρνει _2, _3 κ.ο.κ., ώστε να μη
    χάνεται ποτέ προηγούμενη ουρά (π.χ. η τοπική με --local).
    """
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(folder, f"{prefix}_{stamp}.txt")
    counter = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"{prefix}_{stamp}_{counter}.txt")
        counter += 1
    return path


_path = output_path("results_inbox")
_handle = open(_path, "w", encoding="utf-8")
sys.stdout = Tee(sys.__stdout__, _handle)


@atexit.register
def _close():
    """Κλείνει το αρχείο ακόμη κι αν η εκτέλεση διακοπεί από σφάλμα."""
    sys.stdout = sys.__stdout__
    _handle.close()
    print(f"\nΗ ουρά αποθηκεύτηκε: {_path}")


model = os.getenv("MODEL", "anthropic/claude-haiku-5-5")
if "--local" in sys.argv:
    model = os.getenv("MODEL_LOCAL", "ollama_chat/gemma3:4b")

paths = sorted(glob.glob("samples/*.txt"))
rows = []
total_cost = 0.0
start = time.perf_counter()

for path in paths:
    text = open(path, encoding="utf-8").read()
    ticket, seconds, cost = extract_ticket(text, model=model)
    total_cost += cost
    rows.append((os.path.basename(path), ticket))
    print(".", end="", flush=True)

order = {"ΥΨΗΛΗ": 0, "ΜΕΣΑΙΑ": 1, "ΧΑΜΗΛΗ": 2}

def deadline_key(ticket):
    """Η προθεσμία ως ΕΕΕΕ-ΜΜ-ΗΗ, που ταξινομείται σωστά σαν κείμενο."""
    if ticket.deadline is None:
        return "9999-99-99"          # χωρίς προθεσμία: στο τέλος
    day, month, year = ticket.deadline.split("/")
    return f"{year}-{month}-{day}"

# Πρώτα κατά προτεραιότητα, μετά κατά προθεσμία (η πιο κοντινή πρώτη).
rows.sort(key=lambda row: (order[row[1].priority], deadline_key(row[1])))

print(f"\n\n{'Προτερ.':<8} {'Κατηγορία':<22} {'Προθεσμία':<12} {'Αρ. πρωτ.':<16} Περίληψη")
for name, t in rows:
    deadline = t.deadline or "-"
    protocol = t.protocol_number or "-"
    print(f"{t.priority:<8} {t.category:<22} {deadline:<12} {protocol:<16} {t.summary[:60]}")

print(f"\n{len(rows)} email σε {time.perf_counter() - start:.1f}s | ${total_cost:.4f} | [{model}]")
