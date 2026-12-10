import unittest
from datetime import date

from pydantic import ValidationError

from agents.assessment import AGENT_LABELS, build_verdict, check_evidence
from models.schemas import AgentEvaluation, AgentOpinion, ProcurementCase
from samples import SAMPLES


def clear_opinions():
    return {
        name: AgentOpinion(
            agent=name, stance="clear", score=100, evidence="Unit-test evidence.",
            risk="", missing_information="", recommendation="Verify the original file.",
        )
        for name in AGENT_LABELS if name != "decision_synthesis"
    }


class AssessmentTest(unittest.TestCase):
    def test_mandatory_violations_override_perfect_scores(self):
        case = ProcurementCase.model_validate(SAMPLES["violation"])
        verdict = build_verdict(check_evidence(case), clear_opinions(), {})
        self.assertEqual(verdict.constitutional_score, 100)
        self.assertEqual(verdict.verdict, "NON_COMPLIANT")
        self.assertEqual({finding.reference_id for finding in verdict.critical_issues}, {"gfr_149", "gfr_162"})

    def test_failed_agent_does_not_erase_confirmed_violation(self):
        opinions = clear_opinions()
        del opinions["equity"]
        case = ProcurementCase.model_validate(SAMPLES["violation"])
        verdict = build_verdict(check_evidence(case), opinions, {"equity": "Model timed out"})
        self.assertEqual(verdict.verdict, "NON_COMPLIANT")
        self.assertIsNone(verdict.constitutional_score)
        self.assertTrue(verdict.critical_issues)

    def test_failed_synthesis_cannot_clear_case(self):
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        verdict = build_verdict(check_evidence(case), clear_opinions(), {"decision_synthesis": "Invalid output"})
        self.assertEqual(verdict.verdict, "INCOMPLETE")

    def test_missing_opinion_cannot_clear_case(self):
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        opinions = clear_opinions()
        del opinions["equity"]
        verdict = build_verdict(check_evidence(case), opinions, {})
        self.assertEqual(verdict.verdict, "INCOMPLETE")

    def test_complete_clear_case(self):
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        self.assertEqual(build_verdict(check_evidence(case), clear_opinions(), {}).verdict, "COMPLIANT")

    def test_clear_agent_with_material_risk_requires_review(self):
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        opinions = clear_opinions()
        opinions["equity"].risk = "Eligibility evidence conflicts with the tender."
        self.assertEqual(build_verdict(check_evidence(case), opinions, {}).verdict, "REVIEW_REQUIRED")

    def test_no_case_scope_does_not_assume_jurisdiction(self):
        case = ProcurementCase.model_validate({**SAMPLES["violation"], "scope": "unknown"})
        check = check_evidence(case)
        self.assertFalse(check.violations)
        self.assertEqual(build_verdict(check, clear_opinions(), {}).verdict, "REVIEW_REQUIRED")

    def test_limited_tender_boundary_and_supplier_count(self):
        case = ProcurementCase.model_validate({
            **SAMPLES["violation"], "estimated_value": 5_000_000,
            "registered_suppliers_invited": 4, "gem_available": False, "portal_notice_published": True,
        })
        self.assertFalse(check_evidence(case).violations)
        case.registered_suppliers_invited = 3
        self.assertEqual(check_evidence(case).violations[0].reference_id, "gfr_162")

    def test_emergency_exception_requires_review(self):
        case = ProcurementCase.model_validate(SAMPLES["emergency"])
        check = check_evidence(case)
        self.assertTrue(any("Rule 166" in item for item in check.missing))
        self.assertEqual(build_verdict(check, clear_opinions(), {}).verdict, "REVIEW_REQUIRED")

    def test_legacy_date_avoids_using_new_threshold(self):
        case = ProcurementCase.model_validate(SAMPLES["violation"])
        case.publication_date = date(2024, 7, 9)
        self.assertFalse(check_evidence(case).violations)

    def test_agent_output_requires_a_verdict_relevant_finding(self):
        output = {"score": 85, "evidence": "The case records an open tender.", "recommendation": "Check the original case file."}
        clear = AgentEvaluation.model_validate({**output, "finding": "clear"})
        self.assertEqual(AgentOpinion.from_evaluation("transparency", clear).stance, "clear")

        review = AgentEvaluation.model_validate({
            **output, "finding": "missing_information", "evidence": "The approval is missing.",
        })
        opinion = AgentOpinion.from_evaluation("accountability", review)
        self.assertEqual(opinion.stance, "review")
        self.assertEqual(opinion.missing_information, "The approval is missing.")
        with self.assertRaises(ValidationError):
            AgentEvaluation.model_validate(output)
        opinions = {**clear_opinions(), "accountability": opinion}
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        self.assertEqual(build_verdict(check_evidence(case), opinions, {}).verdict, "REVIEW_REQUIRED")

    def test_invalid_fields_fail_validation(self):
        for values in ({"estimated_value": float("inf")}, {"bid_opening_date": "2023-01-01"}):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                ProcurementCase.model_validate({**SAMPLES["compliant"], **values})


if __name__ == "__main__":
    unittest.main()
