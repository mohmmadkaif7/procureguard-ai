import unittest
from unittest.mock import AsyncMock, patch

from agents.assessment import build_verdict, check_evidence
from main import assess
from models.schemas import ProcurementCase
from samples import SAMPLES
from test_assessment import clear_opinions
from utils.llm_client import OllamaError


def standard_case(**values):
    return ProcurementCase.model_validate({
        **SAMPLES["compliant"],
        "title": "Stock replacement supplies",
        "case_notes": "The authority signed the approval and the rates were benchmarked.",
        "documents_available": ["Evaluation and signed approval"],
        **values,
    })


class EvidenceRegressionTest(unittest.TestCase):
    def assertVerdict(self, case, expected, rule=None):
        verdict = build_verdict(check_evidence(case), clear_opinions(), {})
        self.assertEqual(verdict.verdict, expected)
        if rule:
            self.assertIn(rule, {item.reference_id for item in verdict.critical_issues})

    def test_distinguishes_sanction_from_signed_evaluation(self):
        case = standard_case(
            case_notes="The evaluation is signed. The referenced expenditure sanction cannot be retrieved.",
            documents_available=["Signed evaluation", "Sanction index", "Draft award"],
        )
        self.assertVerdict(case, "REVIEW_REQUIRED")

    def test_confirmed_undisclosed_conflict(self):
        case = standard_case(case_notes=(
            "A signed inquiry established that the panel member held an undisclosed financial interest "
            "in the winning supplier and voted on the award."
        ))
        self.assertVerdict(case, "NON_COMPLIANT", "gfr_175")

    def test_alleged_negated_and_managed_conflicts(self):
        for note, expected in (
            ("The inquiry found a possible conflict of interest and the ownership file is inconclusive.", "REVIEW_REQUIRED"),
            ("The inquiry did not establish an undisclosed financial interest in the supplier by an evaluator.", "REVIEW_REQUIRED"),
            ("A panel member disclosed a financial interest and recused before scoring.", "COMPLIANT"),
        ):
            with self.subTest(note=note):
                self.assertVerdict(standard_case(case_notes=note), expected)

    def test_selective_waiver_of_published_eligibility(self):
        case = standard_case(case_notes=(
            "The published bidding documents required an inspection certificate. "
            "The chosen bidder lacked the inspection certificate. "
            "After bid opening the agency waived it only for the winning bidder."
        ))
        self.assertVerdict(case, "NON_COMPLIANT", "gfr_173")
        case.case_notes = case.case_notes.replace("agency waived", "agency did not waive")
        self.assertFalse(check_evidence(case).violations)

    def test_unverified_eligibility_and_authorised_equivalence(self):
        for status, expected in (("unverified", "REVIEW_REQUIRED"), ("authorised_exception", "COMPLIANT")):
            with self.subTest(status=status):
                self.assertVerdict(standard_case(recorded_evidence={"selection_eligibility": status}), expected)

    def test_mandatory_specification_mismatch_requires_review(self):
        case = standard_case(case_notes=(
            "The published requirements included minimum efficiency. "
            "The selected model's rating certificate has a suffix different from the offered model."
        ))
        self.assertVerdict(case, "REVIEW_REQUIRED")
        self.assertVerdict(standard_case(recorded_evidence={"mandatory_specification": "failed"}),
                           "NON_COMPLIANT", "gfr_173")

    def test_emergency_requires_particular_source_and_competent_approval(self):
        case = standard_case(
            procurement_method="single_source", gem_available=False, gem_used=False,
            gem_purchase_mode=None, exception_claimed=True,
            selection_reason="Only this supplier can meet the emergency delivery deadline.",
            case_notes="Written checks established the deadline. The competent authority approved the purchase.",
        )
        self.assertVerdict(case, "COMPLIANT")
        case.case_notes = "Written checks established the deadline. The competent authority has not approved the purchase."
        self.assertVerdict(case, "REVIEW_REQUIRED")

    def test_compatibility_requires_advice_and_certificate(self):
        for technical_advice, certificate, expected in (
            (True, True, "COMPLIANT"), (False, True, "REVIEW_REQUIRED"), (True, False, "REVIEW_REQUIRED"),
        ):
            with self.subTest(advice=technical_advice, certificate=certificate):
                case = standard_case(
                    procurement_method="single_source", gem_available=False, gem_used=False,
                    gem_purchase_mode=None, exception_claimed=True,
                    recorded_evidence={"approval": "recorded", "single_source": {
                        "basis": "compatibility", "particular_source_necessary": True, "reasons_recorded": True,
                        "complete_proprietary_certificate": certificate, "competent_technical_advice": technical_advice,
                    }},
                )
                self.assertVerdict(case, expected)

    def test_gem_uses_inclusive_thresholds_and_manufacturer_count(self):
        case = standard_case(estimated_value=1_000_000, gem_purchase_mode="other", recorded_evidence={
            "gem_catalogue": {
                "qualifying_manufacturer_count": 3, "lowest_qualifying_selected": True,
                "requirements_met": True, "rates_certified_reasonable": True,
            },
        })
        self.assertVerdict(case, "COMPLIANT")
        case.recorded_evidence.gem_catalogue.qualifying_manufacturer_count = 2
        self.assertVerdict(case, "NON_COMPLIANT", "gfr_149")
        case.estimated_value = 50_000
        self.assertVerdict(case, "COMPLIANT")
        case.estimated_value = 1_000_001
        self.assertVerdict(case, "NON_COMPLIANT", "gfr_149")

    def test_lower_value_gem_bidding_uses_the_competitive_route(self):
        self.assertVerdict(standard_case(estimated_value=700_000), "COMPLIANT")


class AssessmentFlowRegressionTest(unittest.IsolatedAsyncioTestCase):
    async def test_verified_violation_survives_model_unavailability(self):
        unavailable = OllamaError("ollama_unavailable", "The test model is unavailable.", 503)
        with patch("main.check_ollama", AsyncMock(side_effect=unavailable)):
            verified = await assess(ProcurementCase.model_validate(SAMPLES["violation"]))
            self.assertEqual(verified.verdict.verdict, "NON_COMPLIANT")
            self.assertTrue(verified.failed_agents)
            with self.assertRaises(OllamaError):
                await assess(standard_case())
