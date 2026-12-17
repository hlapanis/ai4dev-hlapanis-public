"""Ίδιο με το run_eval.py, αλλά κρατά και αρχείο με τα αποτελέσματα.

Ό,τι βλέπεις στην οθόνη γράφεται ταυτόχρονα στο
results/results_eval_[ΗΜΕΡΟΜΗΝΙΑ].txt

Χρήση:  python run_eval_to_file.py                        (prompt v3, βασικό μοντέλο)
        python run_eval_to_file.py --prompt v1            (η γυμνή προτροπή)
        python run_eval_to_file.py --prompt v2            (η ενδιάμεση)
        python run_eval_to_file.py --model ollama_chat/gemma3:4b
        python run_eval_to_file.py --repeat 3             (κάθε δοκιμή 3 φορές)
        python run_eval_to_file.py --today 15/12/2026     (καρφωμένη «σημερινή»)
"""
import atexit
import json
import os
import sys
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
            # Η κονσόλα των Windows μπορεί να μη δέχεται «✓» ή ελληνικά.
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
    χάνεται ποτέ προηγούμενη μέτρηση (π.χ. άλλο μοντέλο ή άλλη προτροπή).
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


_path = output_path("results_eval")
_handle = open(_path, "w", encoding="utf-8")
sys.stdout = Tee(sys.__stdout__, _handle)


@atexit.register
def _close():
    """Κλείνει το αρχείο ακόμη κι αν η εκτέλεση διακοπεί από σφάλμα."""
    sys.stdout = sys.__stdout__
    _handle.close()
    print(f"\nΤα αποτελέσματα αποθηκεύτηκαν: {_path}")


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
