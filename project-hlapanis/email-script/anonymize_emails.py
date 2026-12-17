import json
import re
import unicodedata
from pathlib import Path

# ================= ΡΥΘΜΙΣΕΙΣ =================
INPUT_DIR = Path("exported_emails")
OUTPUT_DIR = Path("clean_emails")
CUSTOM_RULES_FILE = Path("custom_rules.json")
# ==============================================

INSTITUTIONAL_STOPWORDS = {
    "Από", "Προς", "Θέμα", "Κοιν", "Αρ", "Πρωτ", "Υπουργείο", "Παιδείας",
    "Θρησκευμάτων", "Αθλητισμού", "Διεύθυνση", "Δευτεροβάθμιας", "Πρωτοβάθμιας",
    "Εκπαίδευσης", "Περιφερειακή", "Γενικό", "Λύκειο", "Λυκείου", "Γυμνάσιο",
    "Γυμνασίου", "ΕΠΑΛ", "Επαλ", "ΓΕΛ", "Γελ", "ΔΔΕ", "Δδε", "ΠΔΕ", "ΥΠΑΙΘΑ",
    "Υπαιθα", "Τμήμα", "Γραφείο", "Γραμματεία", "Σύλλογος", "Διδασκόντων",
    "Γονέων", "Κηδεμόνων", "Κεντρική", "Υπηρεσία", "Ελλάδα", "Ελληνική",
    "Δημοκρατία", "Δήμος", "Δήμου", "Περιφέρεια", "Εθνικής", "Αντίστασης",
    "Πληροφορικής", "Φυσικής", "Μαθηματικών", "Φιλολόγων", "Αγγλικών",
    "Γαλλικών", "Γερμανικών", "Πανελλήνιες", "Εξετάσεις", "Πλατφόρμα",
    "Δευτέρα", "Τρίτη", "Τετάρτη", "Πέμπτη", "Παρασκευή", "Σάββατο", "Κυριακή",
    "Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου",
    "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου", "Νοεμβρίου",
    "Δεκεμβρίου", "Καλημέρα", "Καλησπέρα", "Ευχαριστώ", "Ευχαριστούμε",
    "Παρακαλώ", "Παρακαλούμε", "Συνημμένα", "Συνημμένο", "Ενημέρωση",
    "Πρόσκληση", "Ανακοίνωση", "Βεβαίωση", "Αίτηση", "Απόφαση", "Εγκύκλιος",
    "Θέματος", "Σχετ", "Διευθυντής", "Διευθύντρια", "Υποδιευθυντής",
    "Υποδιευθύντρια", "Προϊστάμενος", "Προϊσταμένη", "Εκπαιδευτικός",
    "Εκπαιδευτικοί", "Μαθητής", "Μαθήτρια", "Μαθητές", "Γονέας", "Κηδεμόνας",
    "Κοινωνικής", "Προστασίας", "Πολιτισμού", "Οικονομικής", "Αντιστοιχιών",
    "Βρετανικό", "Συμβούλιο", "Σχολείο", "Σχολείου", "Συμβούλων", "Mail",
    "Admin", "Info", "Support", "NoReply", "Noreply", "Sch", "Gr", "From",
    "To", "Cc", "Subject", "Sent", "Date",
    # Θεσμικά ουσιαστικά: χωρίς αυτά το «Μουσείο» και το «Πανεπιστήμιο»
    # περνούσαν για ονοματεπώνυμα και αντικαθίσταντο με [ΟΝΟΜΑ_xx].
    # Αγγλικά: τώρα που οι κανόνες δέχονται λατινικά, το «Best Regards»
    # ή το «Kind Regards» θα περνούσε για ονοματεπώνυμο.
    "Best", "Kind", "Warm", "Regards", "Wishes", "Sincerely", "Yours",
    "Thanks", "Thank", "Dear", "Team", "Office", "Department", "University",
    "School", "Project", "Programme", "Program", "Committee", "Secretary",
    "Director", "Manager", "Coordinator", "Head", "Senior", "Junior",
    "Μουσείο", "Μουσείου", "Πανεπιστήμιο", "Πανεπιστημίου", "Ίδρυμα",
    "Ιδρύματος", "Οργανισμός", "Οργανισμού", "Ένωση", "Ένωσης",
    "Ομοσπονδία", "Ομοσπονδίας", "Εφορεία", "Εφορείας", "Έκθεση",
    "Έκθεσης", "Κέντρο", "Κέντρου", "Σύνδεσμος", "Συνδέσμου",
    "Εταιρεία", "Εταιρείας", "Επιτροπή", "Επιτροπής", "Ινστιτούτο",
    "Ινστιτούτου", "Βιβλιοθήκη", "Βιβλιοθήκης", "Κρήτης", "Κρήτη"
}

# Θεσμικοί όροι στα αγγλικά: τα εμφανιζόμενα ονόματα αποστολέων τύπου
# «Museum of Natural History» δεν είναι πρόσωπα.
INSTITUTIONAL_STOPWORDS |= {
    "Museum", "Natural", "History", "Institute", "Center", "Centre",
    "Foundation", "Association", "Society", "Travel", "Tours", "Hotel",
    "Group", "Services", "Education", "Academy", "College", "Network",
    "Platform", "Digital", "Learning", "Training", "Newsletter", "News",
    # Λατινικές μεταγραφές ελληνικών θεσμών: το «GYMNASIO» δεν ταιριάζει
    # με το «Γυμνάσιο» της λίστας, είναι άλλο αλφάβητο.
    "Gymnasio", "Lykeio", "Dimotiko", "Nipiagogeio", "Epal", "Gel",
    "Dide", "Pde", "Sxoleio", "Scholeio",
    # Ελληνικοί τύποι που έλειπαν και περνούσαν για επώνυμα
    "Δημοτικό", "Δημοτικού", "Δημοτικά", "Νηπιαγωγείο", "Νηπιαγωγείου",
    "Εσπερινό", "Εσπερινού", "Ημερήσιο", "Ημερήσιου", "Νομού", "Νομός",
    "Μαθητικά", "Μαθητικό", "Συνέδρια", "Συνέδριο", "Συνέδριά",
    "Πανευρωπαϊκά", "Πανευρωπαϊκό", "Ομάδα", "Ομάδας", "Αιτήσεις",
    "Αίτησης", "Εκδρομές", "Εκδρομή", "Αεροπορικές", "Οργανωμένες",
    "Υποψήφιος", "Υποψήφια", "Διδάκτορας", "Αγαπητοί", "Αγαπητές",
    "Αγαπητή", "Αγαπητέ", "Ενημερώνουμε", "Παιδαγωγικού", "Παιδείας",
    "Προσωπικού", "Οριζόντων", "ΚΕΠΕΑ", "ΚΕΔΑΣΥ", "ΕΕΕΕΚ", "ΕΕΠΕΚ",
    "ΥΠΑΙΘ", "Σύρου", "Ερμούπολης", "Κυκλάδων", "Δωδεκανήσου",
    "Αιγαίου", "Αιγαίο", "Νοτίου", "Βορείου", "Νότιο", "Βόρειο",
    # Σύνδεσμοι και άρθρα: ποτέ ονόματα, αλλά περνούσαν από κανόνες με
    # IGNORECASE. Το «και» μόνο του έκανε 64 λανθασμένες αντικαταστάσεις.
    "Και", "Κατά", "Στο", "Στη", "Στην", "Στον", "Των", "Της", "Του",
    "Τον", "Την", "Είναι", "Ότι", "Όπως", "Προς", "Από", "Μετά", "Πριν",
    # Λέξεις λιστών αλληλογραφίας
    "Letter", "List", "Lists", "Exams", "Diferal", "Mailing",
}


def fold(word: str) -> str:
    """Πεζά χωρίς τόνους. Το «ΔΙΕΥΘΥΝΣΗ».capitalize() δίνει «Διευθυνση»,
    που ΔΕΝ ταιριάζει με το τονισμένο «Διεύθυνση» της λίστας: τα ελληνικά
    κεφαλαία χάνουν τον τόνο. Χωρίς αυτό, κάθε κεφαλαιογράμματη θεσμική
    λέξη γλιστρούσε από τον έλεγχο και περνούσε για επώνυμο."""
    return "".join(
        c for c in unicodedata.normalize("NFD", word.lower())
        if not unicodedata.combining(c)
    )


STOPWORDS_FOLDED = {fold(w) for w in INSTITUTIONAL_STOPWORDS}

GR_UPPER = r"\u0391-\u03A9\u0386\u0388-\u038A\u038C\u038E-\u038F"
GR_LOWER = r"\u03B1-\u03C9\u03AC-\u03CE\u0390\u03B0"
GR_WORD = rf"[{GR_UPPER}][{GR_LOWER}]{{2,}}"
WORD_BOUNDARY_LEFT = r"(?<![\w\u0370-\u03FF])"
WORD_BOUNDARY_RIGHT = r"(?![\w\u0370-\u03FF])"


class EmailAnonymizer:
    def __init__(self):
        self.email_map: dict[str, str] = {}
        self.name_map: dict[str, str] = {}
        self.phone_map: dict[str, str] = {}
        self.url_map: dict[str, str] = {}
        self.company_map: dict[str, str] = {}
        self.harvested_name_tokens: set[str] = set()
        self.custom_replacements: dict[str, str] = self._load_custom_rules()

    def _load_custom_rules(self) -> dict[str, str]:
        if not CUSTOM_RULES_FILE.exists():
            return {}
        raw = CUSTOM_RULES_FILE.read_text(encoding="utf-8-sig").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        rules = data.get("exact_replacements", {})
        return dict(sorted(rules.items(), key=lambda x: len(x[0]), reverse=True))

    def _get_email_alias(self, real_email: str) -> str:
        key = real_email.strip().lower()
        if key not in self.email_map:
            idx = len(self.email_map) + 1
            self.email_map[key] = f"user{idx:02d}@example.gr"
        return self.email_map[key]

    def _get_name_alias(self, real_name: str) -> str:
        key = re.sub(r"\s+", " ", real_name.strip()).lower()
        if key not in self.name_map:
            idx = len(self.name_map) + 1
            self.name_map[key] = f"[ΟΝΟΜΑ_{idx:02d}]"
        return self.name_map[key]

    def _get_phone_alias(self, real_phone: str) -> str:
        digits = re.sub(r"\D", "", real_phone)
        if digits not in self.phone_map:
            idx = len(self.phone_map) + 1
            self.phone_map[digits] = f"[ΤΗΛΕΦΩΝΟ_{idx:02d}]"
        return self.phone_map[digits]

    def _get_company_alias(self, real_company: str) -> str:
        key = re.sub(r"\s+", " ", real_company.strip()).lower()
        if key not in self.company_map:
            idx = len(self.company_map) + 1
            self.company_map[key] = f"[ΕΤΑΙΡΕΙΑ_{idx:02d}]"
        return self.company_map[key]

    def _get_url_alias(self, real_url: str) -> str:
        safe_domains = ("myschool.sch.gr", "minedu.gov.gr", "iep.edu.gr", "gov.gr")
        if any(d in real_url.lower() for d in safe_domains):
            return real_url
        if real_url not in self.url_map:
            idx = len(self.url_map) + 1
            self.url_map[real_url] = f"https://example.gr/link_{idx:02d}"
        return self.url_map[real_url]

    def harvest_from_files(self, files: list[Path]) -> None:
        header_re = re.compile(
            r"^[>\s*]*(Από|Προς|Κοιν\.?|From|To|Cc|Bcc)[*\s]*:\s*(.+)$",
            re.MULTILINE | re.IGNORECASE,
        )
        email_re = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

        for filepath in files:
            text = (
                filepath.read_text(encoding="utf-8", errors="replace")
                .replace("\r\n", "\n")
                .replace("\r", "\n")
                .replace("\xa0", " ")
            )
            for _, header_val in header_re.findall(text):
                for addr in email_re.findall(header_val):
                    self._get_email_alias(addr)

                display_part = email_re.sub(" ", header_val)
                display_part = re.sub(r'[<>"\'()\[\]*]+', " ", display_part)
                # Κάθε παραλήπτης χωριστά: «Α. Παπαδόπουλος; 2ο ΓΕΛ Πόλης-Δοκιμής»
                for candidate in re.split(r"[;,]", display_part):
                    self._harvest_display_name(candidate)

    def _harvest_display_name(self, display: str) -> None:
        """Κρατά το εμφανιζόμενο όνομα ΜΟΝΟ αν μοιάζει με πρόσωπο.

        Η παλιά λογική κρατούσε κάθε λέξη 4+ γραμμάτων ξεχωριστά. Σε σχολικό
        γραμματοκιβώτιο οι αποστολείς λέγονται «2ο ΓΕΝΙΚΟ ΛΥΚΕΙΟ ΚΩ» και
        «ΔΙΕΥΘΥΝΣΗ ΔΕ ΔΩΔΕΚΑΝΗΣΟΥ», οπότε μαζεύονταν 163 λέξεις — ΛΥΚΕΙΟ,
        ΓΡΑΦΕΙΟ, ΕΚΠΑΙΔΕΥΣΗΣ, Museum, Crete — και αντικαθίσταντο παντού ως
        επώνυμα. Τώρα η απόφαση παίρνεται για το ΣΥΝΟΛΟ: αν περάσει, κρατάμε
        και το πλήρες όνομα και τις λέξεις του· αν όχι, τίποτα.
        """
        words = [w.strip(".-_'") for w in display.split()]
        words = [w for w in words if w]
        if not 2 <= len(words) <= 3:
            return
        for w in words:
            if len(w) < 3:
                return                      # ΔΕ, ΚΩ, 2ο
            if not w.replace("-", "").isalpha():
                return                      # αριθμοί, σύμβολα
            if fold(w) in STOPWORDS_FOLDED:
                return                      # ΛΥΚΕΙΟ, ΔΙΕΥΘΥΝΣΗ, Museum
            if w.isupper() and len(w) <= 4:
                return                      # ακρωνύμια: ΕΠΑΛ, ΠΔΕ, ΔΔΕΔ
        self.harvested_name_tokens.add(" ".join(words))
        for w in words:
            if len(w) >= 4:
                self.harvested_name_tokens.add(w)

    def _anonymize_header_line(self, match: re.Match) -> str:
        label = match.group(1)
        value = match.group(2)
        emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", value)
        if emails:
            aliases = list(dict.fromkeys(self._get_email_alias(e) for e in emails))
            return f"{label}: {', '.join(aliases)}"
        return f"{label}: user00@example.gr"

    def anonymize_text(self, text: str) -> str:
        # 0. Κανονικοποίηση αλλαγών γραμμής Windows & non-breaking spaces
        text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
        text = re.sub(r"\n{3,}", "\n\n", text)

        # 1. Προσαρμοσμένοι κανόνες με αυστηρά όρια λέξης
        for secret, replacement in self.custom_replacements.items():
            if secret:
                flexible_secret = r"\s+".join(re.escape(part) for part in secret.split())
                if len(secret.strip()) <= 4:
                    pattern = f"{WORD_BOUNDARY_LEFT}{flexible_secret}{WORD_BOUNDARY_RIGHT}"
                else:
                    pattern = flexible_secret
                text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        # 2. Κεφαλίδες Από / Προς / Κοιν. στην κορυφή
        text = re.sub(
            r"^(Από|Προς|Κοιν\.?|Cc|Bcc):\s*(.+)$",
            self._anonymize_header_line,
            text,
            flags=re.MULTILINE,
        )

        # 3. Όλες οι διευθύνσεις email στο σώμα (ακόμη κι αν σπάνε σε δύο γραμμές μετά το @)
        text = re.sub(
            r"[a-zA-Z0-9._%+-]+@\s*[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            lambda m: self._get_email_alias(re.sub(r"\s+", "", m.group(0))),
            text,
        )

        # 4. Ενσωματωμένες και παρατιθέμενες κεφαλίδες (π.χ. From:, >> CC:, >> *From:*)
        text = re.sub(
            r"(?im)^([>\s*]*(?:From|To|Cc|Bcc|Από|Προς|Κοιν\.?)[*\s]*:\s*)(.+<user\d+@example\.gr>.*)$",
            lambda m: m.group(1)
            + ", ".join(dict.fromkeys(re.findall(r"user\d+@example\.gr", m.group(2)))),
            text,
        )

        # 5. URLs
        text = re.sub(
            r"https?://[^\s<>\"')]+|www\.[^\s<>\"')]+",
            lambda m: self._get_url_alias(m.group(0)),
            text,
            flags=re.IGNORECASE,
        )

        # 6. ΑΦΜ, ΑΜΚΑ, IBAN, ΑΜ
        text = re.sub(r"\bGR\s?\d{2}(?:\s?\d{4}){5}\s?\d{3}\b", "[IBAN]", text)
        text = re.sub(r"(?i)\b(Α\.?Φ\.?Μ\.?\s*:?\s*)\d{9}\b", r"\1[ΑΦΜ]", text)
        text = re.sub(r"(?i)\b(Α\.?Μ\.?Κ\.?Α\.?\s*:?\s*)\d{11}\b", r"\1[ΑΜΚΑ]", text)
        text = re.sub(r"(?i)\b(Α\.?Μ\.?\s*:?\s*)\d{5,7}\b", r"\1[ΑΜ]", text)

        # 7. Ελληνικά τηλέφωνα (σταθερά 2xxxxxxxxx και κινητά 69xxxxxxxx σε οποιαδήποτε ομαδοποίηση)
        text = re.sub(
            r"(?<!\d)(?:(?:\+|00)30[\s-]?)?(?:2(?:[\s-]?\d){9}|69(?:[\s-]?\d){8})(?:\s*[/\-]\s*\d{2,6})?(?!\d)",
            lambda m: self._get_phone_alias(m.group(0)),
            text,
        )

        # 8. Διευθύνσεις οδών, Ταχ. Δ/νση & Τ.Κ.
        street_re = re.compile(
            rf"{WORD_BOUNDARY_LEFT}(?:Οδός|οδός|Λ\.|Λεωφ\.|Λεωφόρος|Πλ\.|Πλατεία)\s+{GR_WORD}(?:\s+{GR_WORD}){{0,2}}\s+\d{{1,3}}(?:\s*[-–]\s*\d{{1,3}})?",
        )
        text = street_re.sub("[ΔΙΕΥΘΥΝΣΗ]", text)
        text = re.sub(r"(?im)^(Ταχ\.\s*Δ/νση\s*:\s*)(.+)$", r"\1[ΔΙΕΥΘΥΝΣΗ]", text)
        text = re.sub(r"\bΤ\.?\s?Κ\.?\s*:?\s*\d{3}\s?\d{2}\b", "Τ.Κ. [ΤΚ]", text)
        text = re.sub(rf"\b\d{{5}}(?=\s+(?:{GR_WORD}|\[))", "[ΤΚ]", text)

        # 9. Ρητές ετικέτες ονοματεπωνύμου (π.χ. "Ονοματεπώνυμο: ...")
        text = re.sub(
            r"(?im)^([*\s•-]*Ονοματεπώνυμο\s*:\s*)(.+)$",
            lambda m: f"{m.group(1)}{self._get_name_alias(m.group(2))}",
            text,
        )

        # 10. Ονόματα που συλλέχθηκαν από κεφαλίδες
        for token in sorted(self.harvested_name_tokens, key=len, reverse=True):
            # Τα πλήρη ονόματα πρώτα (ταξινόμηση κατά μήκος), με ελαστικό κενό
            # ώστε να πιάνονται και όταν σπάνε σε δύο γραμμές.
            flexible = r"\s+".join(re.escape(w) for w in token.split())
            text = re.sub(
                f"{WORD_BOUNDARY_LEFT}{flexible}{WORD_BOUNDARY_RIGHT}",
                lambda m: self._get_name_alias(m.group(0)),
                text,
                flags=re.IGNORECASE,
            )

        # 11. Προσφωνήσεις (ονομαστική, γενική, αιτιατική, κλητική) + ονοματεπώνυμο
        title_re = re.compile(
            rf"{WORD_BOUNDARY_LEFT}(κ\.|κος|κου|κα|κας|κυρία|κυρίας|κύριος|κυρίου|κύριε|καθηγητής|καθηγήτρια|καθηγητή|καθηγητά|μαθητής|μαθήτρια|μαθητή|γονέας|γονέα|κηδεμόνας|κηδεμόνα|διευθυντής|διευθύντρια|διευθυντή|διευθυντά)\s+({GR_WORD}(?:[-\s]+{GR_WORD}){{0,2}})",
            flags=re.IGNORECASE,
        )

        def replace_titled_name(m: re.Match) -> str:
            title = m.group(1)
            candidate = m.group(2)
            # Το re.IGNORECASE του title_re κάνει το [Α-Ω] να πιάνει ΚΑΙ πεζά,
            # οπότε περνούσαν λέξεις όπως «και». Το κεφαλαίο το απαιτούμε ρητά.
            if not candidate[:1].isupper():
                return m.group(0)
            words = re.split(r"[-\s]+", candidate)
            if any(fold(w) in STOPWORDS_FOLDED for w in words):
                return m.group(0)
            return f"{title} {self._get_name_alias(candidate)}"

        text = title_re.sub(replace_titled_name, text)

        # 12. Επωνυμίες προμηθευτών/εταιρειών
        company_re = re.compile(
            rf"{WORD_BOUNDARY_LEFT}(εταιρείας|προμηθευτή|επιχείρησης|από)\s+([A-Z{GR_UPPER}]{{3,}}(?:[ \t]+[A-Z{GR_UPPER}]{{2,}})?){WORD_BOUNDARY_RIGHT}"
        )

        def replace_company(m: re.Match) -> str:
            prefix, comp = m.group(1), m.group(2)
            if any(fold(w) in STOPWORDS_FOLDED for w in comp.split()):
                return m.group(0)
            return f"{prefix} {self._get_company_alias(comp)}"

        text = company_re.sub(replace_company, text)

        # 13. Υπογραφές κάτω από χαιρετισμό
        greetings = (
            "Με εκτίμηση|Με τιμή|Με σεβασμό|Με φιλικούς χαιρετισμούς|"
            "Με εκτίμηση και σεβασμό|Φιλικά|Χαιρετισμούς|Χαιρετώ|"
            "Καλή συνέχεια|Ευχαριστώ πολύ"
        )
        # Το όνομα ΔΕΝ επιτρέπεται να περάσει αλλαγή γραμμής. Με \s+ ανάμεσα στις
        # λέξεις, το «Όνομα Επώνυμο\n\nΔιευθυντής» έπιανε και τον τίτλο της
        # επόμενης γραμμής· το «Διευθυντής» είναι stopword, οπότε ο έλεγχος
        # ακύρωνε ΟΛΟΚΛΗΡΗ την αντικατάσταση και το όνομα έμενε ακάλυπτο.
        # Με [ \t]+ και αγκύρωση στο τέλος γραμμής, το όνομα κρίνεται μόνο του.
        # Και λατινικά: ο ξένος συνεργάτης υπογράφει «Francesco Cendron» κάτω
        # από ελληνικό χαιρετισμό. Με μόνο ελληνική κλάση, ο κανόνας πηδούσε
        # τη γραμμή του και ανωνυμοποιούσε την επόμενη.
        sig_re = re.compile(
            rf"((?:{greetings}),?\s+)"
            rf"([A-Z{GR_UPPER}][A-Za-z{GR_UPPER}{GR_LOWER}-]+"
            rf"(?:[ \t]+[A-Z{GR_UPPER}][A-Za-z{GR_UPPER}{GR_LOWER}-]+){{1,2}})[ \t]*$",
            flags=re.MULTILINE,
        )

        def replace_signature(m: re.Match) -> str:
            greeting = m.group(1)
            sig_name = m.group(2).strip()
            words = [w.capitalize() for w in re.split(r"[-\s]+", sig_name)]
            if any(fold(w) in STOPWORDS_FOLDED for w in words):
                return m.group(0)
            return f"{greeting}{self._get_name_alias(sig_name)}"

        text = sig_re.sub(replace_signature, text)

        # 14. Αυτόνομες γραμμές με 2-3 κεφαλαίες λέξεις
        allcaps_line_re = re.compile(
            rf"(?m)^[ \t]*([{GR_UPPER}]{{3,}}(?:[- \t]+[{GR_UPPER}]{{3,}}){{1,2}})[ \t]*$"
        )

        def replace_allcaps_line(m: re.Match) -> str:
            candidate = m.group(1).strip()
            words = [w.capitalize() for w in re.split(r"[-\s]+", candidate)]
            if any(fold(w) in STOPWORDS_FOLDED for w in words):
                return m.group(0)
            return self._get_name_alias(candidate)

        text = allcaps_line_re.sub(replace_allcaps_line, text)

        # 13β. Όνομα κάτω από αξίωμα: «Ο Προϊστάμενος του ...» και από κάτω
        # το ονοματεπώνυμο. Τυπικό σχήμα ελληνικού δημόσιου εγγράφου, χωρίς
        # κανέναν χαιρετισμό, οπότε ο κανόνας 13 δεν το έπιανε ποτέ.
        roles = (
            "Προϊστάμενος|Προϊσταμένη|Διευθυντής|Διευθύντρια|Υποδιευθυντής|"
            "Υποδιευθύντρια|Πρόεδρος|Γραμματέας|Αναπληρωτής|Αναπληρώτρια|"
            "Συντονιστής|Συντονίστρια|Περιφερειακός|Περιφερειακή"
        )
        role_re = re.compile(
            rf"(?m)^([ \t]*(?:Ο|Η)[ \t]+(?:{roles})[^\n]*)\n+([ \t]*)"
            rf"([{GR_UPPER}][{GR_UPPER}{GR_LOWER}-]+"
            rf"(?:[ \t]+[{GR_UPPER}][{GR_UPPER}{GR_LOWER}-]+){{1,2}})[ \t]*$"
        )

        def replace_role_name(m: re.Match) -> str:
            head, indent, cand = m.group(1), m.group(2), m.group(3)
            if any(fold(w) in STOPWORDS_FOLDED for w in re.split(r"[-\s]+", cand)):
                return m.group(0)
            return f"{head}\n{indent}{self._get_name_alias(cand)}"

        text = role_re.sub(replace_role_name, text)

        # 14β. Αυτόνομη γραμμή με ΑΚΡΙΒΩΣ δύο λέξεις Κεφαλαίο+πεζά. Σε όλα τα
        # 41 email το σχήμα αυτό εμφανίστηκε 4 φορές και οι 3 ήταν πραγματικά
        # ονοματεπώνυμα· η τέταρτη ήταν «Πανεπιστήμιο Κρήτης», που καλύπτεται
        # πλέον από τις θεσμικές λέξεις παραπάνω.
        two_word_re = re.compile(
            rf"(?m)^([ \t]*)([A-Z{GR_UPPER}][a-z{GR_LOWER}]{{2,}}[ \t]+"
            rf"[A-Z{GR_UPPER}][a-z{GR_LOWER}]{{2,}})([ \t,.]*)$"
        )

        def replace_two_word_line(m: re.Match) -> str:
            indent, cand, tail = m.group(1), m.group(2), m.group(3)
            if any(fold(w) in STOPWORDS_FOLDED for w in cand.split()):
                return m.group(0)
            return f"{indent}{self._get_name_alias(cand)}{tail}"

        text = two_word_re.sub(replace_two_word_line, text)

        # 14γ. Αυτόνομη γραμμή 2-4 λέξεων όπου ΜΙΑ έχει παύλα. Τα ελληνικά
        # διπλά επώνυμα («Δόξας-Λαμπρινόπουλος», «Έστερ-Στυλιανή») δεν τα
        # έπιανε ο 14β, που απαιτεί ΑΚΡΙΒΩΣ δύο λέξεις χωρίς παύλα.
        # Μέτρηση στα 63 email: 2 ευρήματα, και τα δύο πραγματικά ονόματα.
        _W = rf"[A-Z{GR_UPPER}][a-z{GR_LOWER}]+"
        hyphen_re = re.compile(
            rf"(?m)^([ \t]*)((?:{_W}[ \t]+){{0,2}}{_W}-{_W}"
            rf"|{_W}-{_W}(?:[ \t]+{_W}){{1,2}})([ \t,.]*)$"
        )

        def replace_hyphen_name(m: re.Match) -> str:
            indent, cand, tail = m.group(1), m.group(2), m.group(3)
            parts = re.split(r"[ \t-]+", cand)
            if any(fold(w) in STOPWORDS_FOLDED for w in parts):
                return m.group(0)
            return f"{indent}{self._get_name_alias(cand)}{tail}"

        text = hyphen_re.sub(replace_hyphen_name, text)

        # 14δ. Όνομα μέσα σε όνομα αρχείου εικόνας: «[image: Χ Ψ.png]».
        # Όταν η υπογραφή είναι εικόνα, το όνομα μένει στο filename.
        image_re = re.compile(rf"(\[(?:image|cid)[^\]]*?)({_W}[ \t]+{_W})([^\]]*\])")

        def replace_image_name(m: re.Match) -> str:
            head, cand, tail = m.group(1), m.group(2), m.group(3)
            if any(fold(w) in STOPWORDS_FOLDED for w in cand.split()):
                return m.group(0)
            return f"{head}{self._get_name_alias(cand)}{tail}"

        text = image_re.sub(replace_image_name, text)

        # 14ε. ΚΕΦΑΛΑΙΟ ονοματεπώνυμο στο «Θέμα:», μετά από λέξη που δηλώνει
        # είδος εγγράφου («ΥΠΕΥΘΥΝΗ ΔΗΛΩΣΗ ΤΣΑΡΚΟΥ ΜΑΡΓΑΡΙΤΑ»). Τα ολόκληρα
        # κεφαλαία δεν τα πιάνει κανένας άλλος κανόνας, γιατί όλοι ζητούν
        # Κεφαλαίο+πεζά. Χρειάζονται >=4 γράμματα ανά λέξη: με 3 περνούσε
        # και το «ΓΙΑ» από το «ΑΙΤΗΜΑ ΓΙΑ ΑΝΑΛΩΣΙΜΑ».
        doc_kind = (
            "ΥΠΕΥΘΥΝΗ ΔΗΛΩΣΗ|ΑΠΟΥΣΙΕΣ|ΑΙΤΗΣΗ|ΑΙΤΗΜΑ|ΒΕΒΑΙΩΣΗ|ΔΙΚΑΙΟΛΟΓΗΤΙΚΑ|"
            "ΔΗΛΩΣΗ|ΠΙΣΤΟΠΟΙΗΤΙΚΟ|ΑΔΕΙΑ|ΠΑΡΑΙΤΗΣΗ|ΕΝΣΤΑΣΗ|ΚΑΤΑΓΓΕΛΙΑ"
        )
        subject_re = re.compile(
            rf"(?m)^(Θέμα:[^\n]*?(?:{doc_kind})[ \t:-]+)"
            rf"((?:[{GR_UPPER}]{{4,}}[ \t]+)[{GR_UPPER}]{{4,}})"
        )

        def replace_subject_name(m: re.Match) -> str:
            head, cand = m.group(1), m.group(2)
            if any(fold(w) in STOPWORDS_FOLDED for w in cand.split()):
                return m.group(0)
            return f"{head}{self._get_name_alias(cand)}"

        text = subject_re.sub(replace_subject_name, text)

        # 15. Τελικό πέρασμα: όνομα που αναγνωρίστηκε έστω μία φορά,
        # αντικαθίσταται ΠΑΝΤΟΥ — και μέσα σε πρόταση ή παρένθεση, όπου
        # κανένας δομικός κανόνας δεν φτάνει. Δεν προσθέτει ψευδώς θετικά,
        # γιατί ψάχνει μόνο ονόματα που έχουν ήδη κριθεί ως ονόματα.
        for real_name, alias in sorted(
            self.name_map.items(), key=lambda x: len(x[0]), reverse=True
        ):
            flexible = r"\s+".join(re.escape(w) for w in real_name.split())
            text = re.sub(
                f"{WORD_BOUNDARY_LEFT}{flexible}{WORD_BOUNDARY_RIGHT}",
                alias,
                text,
                flags=re.IGNORECASE,
            )

        return text


def run_anonymization():
    if not INPUT_DIR.exists():
        raise FileNotFoundError(f"Δεν βρέθηκε ο φάκελος εισόδου: {INPUT_DIR.resolve()}")

    txt_files = sorted(INPUT_DIR.glob("*.txt"))
    if not txt_files:
        print("Δεν βρέθηκαν αρχεία .txt στον φάκελο exported_emails.")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for old_file in OUTPUT_DIR.glob("*.txt"):
        old_file.unlink()

    anonymizer = EmailAnonymizer()
    anonymizer.harvest_from_files(txt_files)

    leftover_caps: set[str] = set()
    caps_check_re = re.compile(
        rf"{WORD_BOUNDARY_LEFT}(?:{GR_WORD}|[{GR_UPPER}]{{3,}}){WORD_BOUNDARY_RIGHT}"
    )

    for idx, filepath in enumerate(txt_files, start=1):
        raw_text = filepath.read_text(encoding="utf-8", errors="replace")
        clean_text = anonymizer.anonymize_text(raw_text)

        num_match = re.match(r"^(\d+)", filepath.name)
        prefix = num_match.group(1) if num_match else f"{idx:03d}"
        out_path = OUTPUT_DIR / f"{prefix}_email.txt"
        out_path.write_text(clean_text, encoding="utf-8")

        for word in caps_check_re.findall(clean_text):
            if (
                fold(word) not in STOPWORDS_FOLDED
            ):
                leftover_caps.add(word)

    print(f"Ολοκληρώθηκε! Ανωνυμοποιήθηκαν {len(txt_files)} αρχεία στο: {OUTPUT_DIR.resolve()}")
    print(
        f"Αντικαταστάθηκαν: {len(anonymizer.email_map)} emails, "
        f"{len(anonymizer.name_map)} ονόματα, "
        f"{len(anonymizer.phone_map)} τηλέφωνα, "
        f"{len(anonymizer.company_map)} εταιρείες."
    )
    if leftover_caps:
        sample = sorted(leftover_caps)[:60]
        print("\n[Έλεγχος] Κεφαλαίες λέξεις που απέμειναν:")
        print(", ".join(sample))


if __name__ == "__main__":
    run_anonymization()