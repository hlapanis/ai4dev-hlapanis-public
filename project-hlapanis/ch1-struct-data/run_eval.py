"""Τρέχει το σύνολο δοκιμών του eval_cases.json και δίνει σκορ.

Χρήση:  python run_eval.py                        (prompt v3, βασικό μοντέλο)
        python run_eval.py --prompt v1            (η γυμνή προτροπή)
        python run_eval.py --prompt v2            (η ενδιάμεση)
        python run_eval.py --model ollama_chat/gemma3:4b
        python run_eval.py --repeat 3             (κάθε δοκιμή 3 φορές)
        python run_eval.py --today 13/12/2026     (καρφωμένη «σημερινή»)
"""
import json
import os
import sys
from kerberos_ticket import extract_ticket

def option(name, default):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default

prompt = option("--prompt", "v3")
model = option("--model", os.getenv("MODEL", "anthropic/claude-haiku-5-5"))
repeat = int(option("--repeat", "1"))
# Καρφώνοντας τη «σημερινή» ημερομηνία, το σκορ δεν αλλάζει από μέρα σε μέρα.
today = option("--today", None)
cases = json.load(open("eval_cases.json", encoding="utf-8"))
fields = ["category", "priority", "deadline", "protocol_number"]

passed = 0
total = 0
errors = 0        # περιπτώσεις που δεν έδωσαν καθόλου έγκυρο ticket
total_seconds = 0.0
total_cost = 0.0

print(f"prompt {prompt} | {model} | {len(cases)} δοκιμές x {repeat}\n")
for case in cases:
    text = open(case["file"], encoding="utf-8").read()
    for _ in range(repeat):
        try:
            ticket, seconds, cost = extract_ticket(text, model=model, prompt=prompt, today=today)
        except ValueError as e:
            # Μια αποτυχία δεν σταματά τη μέτρηση: μετράει ως αποτυχία σε ΟΛΑ τα πεδία.
            total += len(fields)
            errors += 1
            print(f"{os.path.basename(case['file']):<36} ΣΦΑΛΜΑ: {e}")
            continue
        total_seconds += seconds
        total_cost += cost
        marks = []
        for field in fields:
            expected = case[field]
            actual = getattr(ticket, field)
            total += 1
            if actual == expected:
                passed += 1
                marks.append("✓")
            else:
                marks.append(f"✗({actual})")
        print(f"{os.path.basename(case['file']):<36} " + "  ".join(marks))

score = passed / total * 100
line = f"\nΣΚΟΡ: {passed}/{total} = {score:.0f}% | {total_seconds:.1f}s | ${total_cost:.4f}"
if errors:
    # Το κόστος των αποτυχημένων κλήσεων δεν επιστρέφεται, άρα δεν μετριέται εδώ.
    line += f" | {errors} χωρίς έγκυρο ticket (κόστος τους δεν μετρήθηκε)"
print(line)
