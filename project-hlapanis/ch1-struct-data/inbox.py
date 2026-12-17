"""Όλα τα email του φακέλου samples γίνονται ημερήσια ουρά εργασιών.

Χρήση:  python inbox.py
        python inbox.py --local
"""
import glob
import os
import sys
import time
from kerberos_ticket import extract_ticket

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
