"""Evidence checks and deterministic screening decisions."""

from dataclasses import dataclass, field
from datetime import date

from agents.record_evidence import APPROVAL, RecordText
from models.schemas import AgentOpinion, CaseEvidence, CourtVerdict, ProcurementCase, ProcurementMethod, RuleFinding

THRESHOLD_AMENDMENT = date(2024, 7, 10)
STANDARD_TENDER_LIMIT = 5_000_000
GEM_DIRECT_LIMIT = 50_000
GEM_CATALOGUE_LIMIT = 1_000_000

AGENT_LABELS = {
    "transparency": "Transparency",
    "equity": "Equity",
    "legality": "Legality",
    "accountability": "Accountability",
    "social_justice": "Social Justice",
    "decision_synthesis": "Decision Synthesis",
}


@dataclass
class EvidenceCheck:
    violations: list[RuleFinding] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    route_gaps: list[str] = field(default_factory=list)

    def violation(self, reference_id: str, message: str, action: str) -> None:
        self.violations.append(RuleFinding(reference_id=reference_id, message=message, action=action))

    def route_gap(self, message: str) -> None:
        self.missing.append(message)
        self.route_gaps.append(message)

    def additional_route_concerns(self, opinion: AgentOpinion) -> tuple[str, str]:
        risk = opinion.risk
        missing = opinion.missing_information
        for issue in self.violations:
            text = f"{issue.reference_id}: {issue.message}"
            if risk == text or risk.startswith(text + " "):
                risk = risk[len(text):].lstrip()
        for gap in self.route_gaps:
            if missing == gap or missing.startswith(gap + " "):
                missing = missing[len(gap):].lstrip()
        return risk, missing


def check_evidence(case: ProcurementCase) -> EvidenceCheck:
    check = EvidenceCheck()
    if not case.publication_date:
        check.missing.append("Provide the tender notice date or the start date of the procurement.")
    if not case.bids:
        check.missing.append("Provide the bids or quotations used to select the supplier.")
    if not case.selected_vendor or not case.selection_reason:
        check.missing.append("Provide the recommended supplier and the selection rationale.")
    elif case.bids and not any(
        bid.vendor_name.casefold() == case.selected_vendor.casefold() for bid in case.bids
    ):
        check.missing.append("Reconcile the selected supplier with the submitted bid record.")
    if not case.documents_available:
        check.missing.append("List the tender, evaluation and approval records available for review.")

    if case.scope != "central_goods_standard":
        check.route_gap("Confirm applicable rules manually. Automated checks cover standard domestic Central Government goods only.")
        return check
    if not case.publication_date or case.publication_date < THRESHOLD_AMENDMENT:
        check.route_gap("Establish the rules in force at the start date before applying the current thresholds.")
        return check

    record = RecordText.from_case(case)
    facts = case.recorded_evidence or CaseEvidence()
    check_case_record(case, check, facts, record)
    check_gem(case, check, facts, record)
    method = case.procurement_method
    if method == ProcurementMethod.LIMITED_TENDER:
        if case.exception_claimed is True or (
            case.estimated_value > STANDARD_TENDER_LIMIT and case.exception_claimed is None
        ):
            check.route_gap("Verify the invoked or possible limited-tender exception under Rule 162(iii).")
        elif case.estimated_value > STANDARD_TENDER_LIMIT:
            check.violation(
                "gfr_162", "Limited tender exceeds ₹50 lakh and the record declares no exception.",
                "Use the applicable competitive route or document an admissible Rule 162(iii) exception.",
            )
        if case.registered_suppliers_invited is None:
            check.route_gap("Provide the number of registered suppliers invited to the limited tender.")
        elif case.registered_suppliers_invited <= 3 and case.exception_claimed is False:
            check.violation(
                "gfr_162", "The record shows three or fewer registered suppliers were invited.",
                "Invite more than three registered suppliers or send the case for exception review.",
            )
        elif case.registered_suppliers_invited <= 3:
            check.route_gap("Verify the basis for inviting three or fewer registered suppliers.")
    elif method == ProcurementMethod.SINGLE_SOURCE:
        if case.exception_claimed is False:
            check.violation(
                "gfr_166", "The record declares no permitted basis for the single-source route.",
                "Use a competitive route or document a supported Rule 166 ground and required approvals.",
            )
        elif not single_source_supported(facts, record):
            check.route_gap("Verify the Rule 166 ground, supporting records, and competent authority approval.")
    elif case.exception_claimed is True:
        check.route_gap("Verify the claimed procurement exception and its supporting approval.")
    elif case.gem_used is False and case.estimated_value >= STANDARD_TENDER_LIMIT:
        if not case.bid_submission_deadline or not case.bid_documents_available_date:
            check.route_gap("Provide the bid submission deadline and the date bidding documents became available.")
        else:
            start = max(case.publication_date, case.bid_documents_available_date)
            if (case.bid_submission_deadline - start).days < 21:
                check.route_gap("Review the shorter bid window against the ordinary three-week period in Rule 161(vi).")

    portal_notice_required = method == ProcurementMethod.LIMITED_TENDER or (
        method == ProcurementMethod.OPEN_TENDER and case.gem_used is False
        and case.estimated_value >= STANDARD_TENDER_LIMIT
    )
    if portal_notice_required:
        reference = "gfr_162" if method == ProcurementMethod.LIMITED_TENDER else "gfr_161"
        if case.portal_notice_published is False and case.exception_claimed is False:
            check.violation(
                reference, "The notice was not published on both required portals.",
                "Verify publication on GeM and GeM-CPPP before proceeding.",
            )
        elif case.portal_notice_published is not True:
            check.route_gap("Verify publication on GeM and GeM-CPPP.")
    return check


def check_case_record(case: ProcurementCase, check: EvidenceCheck, facts: CaseEvidence, record: RecordText) -> None:
    if facts.approval in {"unverified", "absent"} or record.uncertain(APPROVAL):
        check.missing.append("Verify the competent authority's expenditure sanction or award approval under Rule 145.")

    conflict = facts.evaluator_conflict
    confirmed_text = record.confirmed_conflict()
    if conflict == "confirmed_undisclosed" or (conflict is None and confirmed_text):
        check.violation(
            "gfr_175", "The record establishes an undisclosed evaluator conflict during the procurement decision.",
            "Refer the conflict and affected evaluation for authorised integrity review before relying on the award.",
        )
    elif conflict == "unresolved" or confirmed_text or record.unresolved_conflict():
        check.missing.append("Reconcile the reported evaluator conflict, disclosure and participation under Rule 175.")

    if not case.selected_vendor:
        return
    eligibility = facts.selection_eligibility
    waived = record.selective_eligibility_waiver()
    if eligibility == "fails_without_exception" or (eligibility is None and waived):
        check.violation(
            "gfr_173", "The proposed supplier fails a published mandatory requirement without an authorised exception.",
            "Apply the disclosed eligibility requirements consistently and re-evaluate the recommendation.",
        )
    elif eligibility == "unverified" or waived:
        check.missing.append("Reconcile the selected bidder's mandatory eligibility and the basis of any waiver.")
    if facts.mandatory_specification == "failed":
        check.violation(
            "gfr_173", "The selected offer is documented as failing an applicable mandatory specification.",
            "Verify the actual offered model and re-evaluate against the disclosed specification.",
        )
    elif facts.mandatory_specification == "unverified" or record.unresolved_specification():
        check.missing.append("Verify that the mandatory specification or certificate covers the selected offer.")


def single_source_supported(facts: CaseEvidence, record: RecordText) -> bool:
    source = facts.single_source
    if facts.approval in {"unverified", "absent"} or record.uncertain(APPROVAL):
        return False
    if source is None:
        return record.emergency_supported()
    if not (source.particular_source_necessary is True and source.reasons_recorded is True and facts.approval == "recorded"):
        return False
    if source.basis == "emergency":
        return True
    return source.complete_proprietary_certificate is True and (
        source.basis == "sole_manufacturer" or source.competent_technical_advice is True
    )


def check_gem(case: ProcurementCase, check: EvidenceCheck, facts: CaseEvidence, record: RecordText) -> None:
    if case.gem_used is True and record.reports_conflicting_gem_award():
        check.route_gap("Reconcile the declared GeM route with the cancellation and apparent off-platform order.")
    if case.gem_available is None or case.gem_used is None:
        check.route_gap("Confirm GeM availability and whether the purchase was conducted on GeM.")
    elif case.gem_available and not case.gem_used:
        if case.exception_claimed is False:
            check.violation(
                "gfr_149", "The item was available on GeM but the purchase was made outside GeM with no declared exception.",
                "Use GeM or produce the applicable exemption and approval.",
            )
        else:
            check.route_gap("Verify a valid exemption for the off-GeM purchase.")
    elif case.gem_used and case.gem_available is False:
        check.route_gap("Reconcile the reported GeM purchase with the reported lack of GeM availability.")
    elif case.gem_used and case.estimated_value > GEM_CATALOGUE_LIMIT:
        if not case.gem_purchase_mode:
            check.route_gap("Verify the GeM online bidding or reverse auction record.")
        elif case.gem_purchase_mode != "bid_or_auction":
            if case.exception_claimed is False:
                check.violation(
                    "gfr_149", "The recorded GeM route was not online bidding or reverse auction for a purchase above ₹10 lakh.",
                    "Validate the applicable route and conduct GeM bidding or reverse auction where required.",
                )
            else:
                check.route_gap("Verify the GeM purchasing route and any applicable exception.")
    elif case.gem_used and case.gem_purchase_mode != "bid_or_auction":
        check_catalogue(case, check, facts, record)


def check_catalogue(case: ProcurementCase, check: EvidenceCheck, facts: CaseEvidence, record: RecordText) -> None:
    if case.gem_purchase_mode is None:
        check.route_gap("Identify the GeM catalogue, online bidding or reverse auction route.")
        return
    comparison_required = case.estimated_value > GEM_DIRECT_LIMIT
    catalogue = facts.gem_catalogue
    if catalogue is None:
        if not record.catalogue_supported(comparison_required=comparison_required):
            check.route_gap("Verify Rule 149 catalogue requirements, rate reasonableness and any required manufacturer comparison.")
        return

    count = catalogue.qualifying_manufacturer_count
    if catalogue.requirements_met is False or (
        comparison_required and ((count is not None and count < 3) or catalogue.lowest_qualifying_selected is False)
    ):
        if case.exception_claimed is False:
            check.violation(
                "gfr_149", "The GeM catalogue record fails an applicable selection or manufacturer comparison requirement.",
                "Confirm the applicable GeM route and repeat the comparison if required.",
            )
        else:
            check.route_gap("Verify the GeM catalogue shortfall and applicability of any exception.")
    elif not (catalogue.requirements_met is True and catalogue.rates_certified_reasonable is True
              and (not comparison_required or (count is not None and count >= 3
                                               and catalogue.lowest_qualifying_selected is True))):
        check.route_gap("Verify the qualifying catalogue offers, rate reasonableness and recorded selection.")


def build_verdict(
    evidence: EvidenceCheck, opinions: dict[str, AgentOpinion], failures: dict[str, str],
) -> CourtVerdict:
    missing = list(evidence.missing)
    risks = []
    recommendations = [issue.action for issue in evidence.violations]
    for agent, opinion in opinions.items():
        label = AGENT_LABELS[agent]
        risk, gap = opinion.risk, opinion.missing_information
        if agent == "legality":
            risk, gap = evidence.additional_route_concerns(opinion)
        if gap:
            missing.append(f"{label}: {gap}")
        if risk:
            risks.append(f"{label}: {risk}")
        if opinion.stance == "review" and not (opinion.risk or opinion.missing_information):
            risks.append(f"{label}: {opinion.evidence}")
        if opinion.stance == "review" or opinion.risk or opinion.missing_information:
            recommendations.append(opinion.recommendation)

    all_specialists_reported = set(opinions) == set(AGENT_LABELS) - {"decision_synthesis"}
    if evidence.violations:
        status = "NON_COMPLIANT"
        summary = "The submitted facts conflict with one or more mandatory checks. Review the findings and resolve the violations."
        if failures or not all_specialists_reported:
            recommendations.append("Repeat the incomplete specialist analysis after addressing the mandatory findings.")
    elif failures or not all_specialists_reported:
        status = "INCOMPLETE"
        summary = "One or more required AI evaluations could not be completed. Review the available checks before retrying."
        recommendations.append("Restore the local model and repeat the assessment.")
    elif missing or risks:
        status = "REVIEW_REQUIRED"
        summary = "The available evidence requires manual review before a compliance conclusion."
        if missing:
            recommendations.append("Supply the missing evidence and review the case again.")
    else:
        status = "COMPLIANT"
        summary = "The submitted evidence cleared the checks in scope. An authorized official should verify the full record."
        recommendations.append("Verify the original records and applicable circulars before making an award decision.")

    scores = {name: opinion.score for name, opinion in opinions.items()}
    return CourtVerdict(
        verdict=status,
        constitutional_score=round(sum(scores.values()) / len(scores), 1) if all_specialists_reported else None,
        score_breakdown=scores, critical_issues=evidence.violations, citizen_summary=summary,
        mandatory_actions=list(dict.fromkeys(recommendations)), missing_information=missing,
        risk_indicators=risks,
    )
