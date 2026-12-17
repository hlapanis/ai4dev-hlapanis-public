"""Διάλεξη 11: prompt caching. Το ίδιο μεγάλο βιβλίο πρωτοκόλλου σε τρεις ερωτήσεις.

Η πρώτη κλήση γράφει το βιβλίο στην cache του παρόχου. Οι επόμενες το διαβάζουν από εκεί, φθηνότερα.
Η cache ζει περίπου 5 λεπτά: αν το τρέξετε ξανά μέσα σε 5 λεπτά, και η πρώτη ερώτηση διαβάζει από cache.

Για το project: οι οδηγίες του Κέρβερου (ορισμοί 5 κατηγοριών, κανόνες προτεραιότητας,
κανόνες προθεσμίας) είναι ΙΔΙΕΣ για όλα τα email της ημέρας. Αυτό ακριβώς κερδίζει η cache.

Χρήση:  python cache_demo.py
        python cache_demo.py --no-cache     (το ίδιο χωρίς cache, για σύγκριση)
"""
import sys
import time
from kerberos_memory import MODEL, ask

register = open("protokollo.txt", encoding="utf-8").read()
text = ("Είσαι ο Κέρβερος, βοηθός του Διευθυντή ενός Γενικού Λυκείου. Απαντάς σε μία πρόταση, "
        "μόνο από το βιβλίο πρωτοκόλλου.\n\n<protokollo>\n" + register + "\n</protokollo>")
block = {"type": "text", "text": text}
if "--no-cache" not in sys.argv:
    block["cache_control"] = {"type": "ephemeral"}
system = {"role": "system", "content": [block]}
questions = ["Ποιο είναι το θέμα του εγγράφου ΑΠ-001;",
             "Ποιος είναι ο αποστολέας του εγγράφου ΑΠ-050;",
             "Ποια ενέργεια προβλέπεται για το έγγραφο ΑΠ-100;"]

print(f"{'#':<3}{'είσοδος':>9}{'γράφτηκαν':>11}{'διαβάστηκαν':>13}{'κόστος $':>11}{'χρόνος':>8}  απάντηση")
start = time.perf_counter()
total = 0.0
for i, question in enumerate(questions, start=1):
    answer, n, seconds = ask([system, {"role": "user", "content": question}], MODEL, "cache_demo")
    print(f"{i:<3}{n['input']:>9}{n['cache_write']:>11}{n['cache_read']:>13}{n['cost']:>11.5f}{seconds:>7.1f}s  {answer[:60]}")
    total += n["cost"]
print(f"\nΣύνολο: κόστος ${total:.5f} · χρόνος {time.perf_counter() - start:.1f}s")
