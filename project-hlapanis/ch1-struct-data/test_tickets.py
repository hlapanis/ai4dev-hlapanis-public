"""Το σύνολο δοκιμών ως κανονικά tests του pytest.

Χρήση:  pytest -v test_tickets.py
Κάθε test καλεί το μοντέλο, άρα κοστίζει λίγο και χρειάζεται δίκτυο.
"""
import json
import pytest
from kerberos_ticket import extract_ticket

# Καρφωμένη «σημερινή» ημερομηνία: αλλιώς οι κανόνες προθεσμίας της προτροπής
# θα έδιναν άλλο αποτέλεσμα κάθε μέρα και τα tests δεν θα ήταν επαναλήψιμα.
TODAY = "13/12/2026"

CASES = json.load(open("eval_cases.json", encoding="utf-8"))

@pytest.mark.parametrize("case", CASES, ids=[c["file"] for c in CASES])
def test_ticket(case):
    text = open(case["file"], encoding="utf-8").read()
    ticket, _, _ = extract_ticket(text, today=TODAY)
    assert ticket.category == case["category"]
    assert ticket.priority == case["priority"]
    assert ticket.deadline == case["deadline"]
    assert ticket.protocol_number == case["protocol_number"]
