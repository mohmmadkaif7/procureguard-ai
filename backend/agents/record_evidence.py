"""Recognise explicit documentary facts in legacy text fields.

Uncertain language is routed to review. Hard findings require affirmative,
case-specific statements, or the caller's corresponding structured evidence.
"""

import re
from dataclasses import dataclass
from functools import cached_property

from models.schemas import ProcurementCase

UNCERTAIN = (
    r"\b(?:unverified|unavailable|unresolved|unclear|unconfirmed|inconclusive|missing|pending|"
    r"cannot (?:establish|be (?:retrieved|verified|confirmed))|could not (?:locate|retrieve|verify)|"
    r"not (?:available|found|recorded|verified|confirmed|signed|retrievable)|"
    r"no (?:signed |dated )?(?:evidence|record|copy|approval|sanction))\b"
)
QUALIFIED = (
    r"\b(?:if|whether|possible|suspected|alleged|allegation|rumou?r|hypothetical|"
    r"not (?:find|found|establish|established|confirm|confirmed)|no (?:finding|evidence))\b"
)
APPROVAL = r"\b(?:approval|sanction|competent authority)\b"
CONFLICT = r"\b(?:conflicts? of interest|business (?:tie|relationship|arrangement)|financial (?:interest|stake|relationship)|shareholding)\b"
SPECIFICATION = r"\b(?:certificate|test report|test result|rating|specification|qualification)\b"
MISMATCH = r"\b(?:mismatch(?:es)?|disputed|different from|does not match|cannot be (?:linked|matched))\b"
MANUFACTURERS = r"\b(\d+|three|four|five|six|seven|eight|nine|ten)\s+(?:distinct|different)\s+manufacturers\b"
NUMBER_WORDS = dict(zip("three four five six seven eight nine ten".split(), range(3, 11), strict=True))


def matches(pattern, text):
    return bool(re.search(pattern, text, re.IGNORECASE))


@dataclass(frozen=True)
class RecordText:
    notes: str
    rationale: str

    @classmethod
    def from_case(cls, case: ProcurementCase):
        return cls(case.case_notes, case.selection_reason)

    @cached_property
    def clauses(self):
        return tuple(re.split(r"[.!?;\r\n]+", f"{self.notes}\n{self.rationale}"))

    def uncertain(self, subject):
        return any(matches(subject, clause) and matches(UNCERTAIN, clause) for clause in self.clauses)

    def confirmed_conflict(self):
        # Require an affirmative record of the relationship, nondisclosure and
        # participation in a decision. An allegation or a disclosed tie is insufficient.
        return any(
            not matches(QUALIFIED, clause)
            and matches(r"\b(?:investigation|audit|inquiry|records?|minutes)\b", clause)
            and matches(r"\b(?:found|established|confirmed|documented)\b", clause)
            and matches(r"\b(?:evaluator|(?:board|panel|committee) (?:chair|member)|evaluation officer)\b", clause)
            and matches(r"\b(?:bidder|supplier|tenderer)\b", clause)
            and matches(CONFLICT, clause)
            and matches(r"\b(?:undisclosed|concealed|did not disclose)\b", clause)
            and matches(r"\b(?:voted|vote|scored|graded|ranked|participated|signed the evaluation)\b", clause)
            and not matches(r"\b(?:recused|abstained|did not (?:vote|score|participate))\b", clause)
            for clause in self.clauses
        )

    def unresolved_conflict(self):
        return any(
            matches(CONFLICT, clause) and (matches(UNCERTAIN, clause) or matches(QUALIFIED, clause))
            and not matches(r"\b(?:cleared|dismissed|no conflict of interest|disclosed and recused)\b", clause)
            for clause in self.clauses
        )

    def selective_eligibility_waiver(self):
        mandatory = any(
            matches(r"\b(?:published|tender|bidding documents?)\b", clause)
            and matches(r"\b(?:required|mandatory|unresponsive|disqualif\w*)\b", clause)
            and matches(SPECIFICATION, clause) and not matches(QUALIFIED, clause)
            for clause in self.clauses
        )
        waived = any(
            matches(r"\bwaiv(?:ed|ing)\b", clause)
            and matches(r"\bonly for (?:the |its )?(?:winning|selected|favou?red)\b", clause)
            and matches(r"\b(?:after (?:bid )?(?:clos\w+|deadline|opening))\b", clause)
            and not matches(QUALIFIED, clause) and not matches(r"\b(?:never|did not|not waived)\b", clause)
            for clause in self.clauses
        )
        failed = any(
            matches(r"\b(?:selected|winning|chosen)\b", clause)
            and matches(r"\b(?:had no|lacked|failed|did not meet|was ineligible)\b", clause)
            and (matches(SPECIFICATION, clause) or matches(r"\b(?:ineligible|equivalence)\b", clause))
            and not matches(QUALIFIED, clause)
            for clause in self.clauses
        )
        return mandatory and failed and waived

    def unresolved_specification(self):
        return any(
            matches(r"\b(?:selected|winning|proposed|offered model|supplied model|rating register)\b", clause)
            and matches(SPECIFICATION, clause)
            and (matches(UNCERTAIN, clause) or matches(MISMATCH, clause))
            and not matches(r"\b(?:resolved|reconciled|no mismatch)\b", clause.replace("unresolved", ""))
            for clause in self.clauses
        )

    def reports_conflicting_gem_award(self):
        cancelled = any(
            matches(r"\b(?:auction|tender|bidding)\b", clause)
            and matches(r"\b(?:cancelled|canceled|withdrawn|closed without (?:an )?award)\b", clause)
            and not matches(QUALIFIED, clause)
            and not matches(r"\b(?:not|never) (?:cancelled|canceled|withdrawn|closed)\b", clause)
            for clause in self.clauses
        )
        off_platform_order = any(
            matches(r"\b(?:purchase order|award letter|order confirmation)\b", clause)
            and matches(r"\b(?:signed|issued|executed)\b", clause)
            and matches(r"\b(?:outside GeM|off[- ](?:GeM|platform)|(?:direct email|offline) quotation)\b", clause)
            and not matches(QUALIFIED, clause)
            and not matches(r"\b(?:not|never) (?:signed|issued|executed)\b|\b(?:draft|superseded|voided)\b", clause)
            for clause in self.clauses
        )
        return cancelled and off_platform_order

    def emergency_supported(self):
        if self.uncertain(APPROVAL) or self.uncertain(r"\b(?:source|supplier|dispatch|delivery)\b"):
            return False
        return (
            matches(r"\b(?:emergency|emergent)\b", f"{self.notes} {self.rationale}")
            and any(
                matches(r"\bonly\s+(?:\w+\s+){0,5}(?:source|supplier|firm)\b", clause)
                and matches(r"\b(?:deliver|dispatch|supply|restoration)\w*\b", clause)
                and not matches(QUALIFIED, clause)
                for clause in self.clauses
            )
            and any(
                matches(r"\bcompetent authority\b", clause) and matches(r"\b(?:approved|sanctioned)\b", clause)
                and not matches(QUALIFIED, clause)
                and not matches(r"\b(?:not|never|after the (?:order|purchase))\b", clause)
                for clause in self.clauses
            )
            and matches(r"\b(?:recorded|documented|written|signed)\b", self.notes)
        )

    def catalogue_supported(self, *, comparison_required):
        if self.uncertain(r"\b(?:manufacturer|delivery|price|quality|catalogue)\w*\b"):
            return False
        requirements = all(matches(rf"\b{word}\b", self.notes) for word in ("quality", "specification", "delivery"))
        rates = matches(r"\b(?:benchmarked|benchmark rate|price reasonableness|rates? (?:were )?certified reasonable)\b", self.notes)
        if not (requirements and rates):
            return False
        if not comparison_required:
            return True
        for clause in self.clauses:
            number = re.search(MANUFACTURERS, clause, re.IGNORECASE)
            if number and not matches(QUALIFIED, clause):
                value = number[1].lower()
                if (int(value) if value.isdecimal() else NUMBER_WORDS[value]) >= 3:
                    return matches(r"\blowest (?:priced |price )?(?:qualifying|responsive|eligible)\b", f"{self.notes} {self.rationale}")
        return False
