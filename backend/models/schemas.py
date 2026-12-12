from datetime import date
from enum import Enum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=220)]
FINDING_TEXT_LIMIT = 400
FindingText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=FINDING_TEXT_LIMIT)]
GeneratedText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1800)]


class ProcurementMethod(str, Enum):
    OPEN_TENDER = "open_tender"
    LIMITED_TENDER = "limited_tender"
    SINGLE_SOURCE = "single_source"


class VendorBid(BaseModel):
    vendor_name: ShortText
    bid_amount: float = Field(gt=0, allow_inf_nan=False)
    is_msme: bool | None = None
    technical_score: float | None = Field(None, ge=0, le=100, allow_inf_nan=False)


class SingleSourceEvidence(BaseModel):
    """Declared facts from the justification and approvals for a Rule 166 purchase."""

    model_config = ConfigDict(extra="forbid", strict=True)

    basis: Literal["emergency", "sole_manufacturer", "compatibility"]
    particular_source_necessary: bool | None = None
    reasons_recorded: bool | None = None
    complete_proprietary_certificate: bool | None = None
    competent_technical_advice: bool | None = None


class GeMCatalogueEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    qualifying_manufacturer_count: int | None = Field(None, ge=0)
    lowest_qualifying_selected: bool | None = None
    requirements_met: bool | None = None
    rates_certified_reasonable: bool | None = None


class CaseEvidence(BaseModel):
    """Optional facts supported by the submitted record, never LLM-generated."""

    model_config = ConfigDict(extra="forbid", strict=True)

    approval: Literal["recorded", "unverified", "absent"] | None = None
    evaluator_conflict: Literal["cleared", "disclosed_and_recused", "unresolved", "confirmed_undisclosed"] | None = None
    selection_eligibility: Literal["meets_requirements", "authorised_exception", "unverified", "fails_without_exception"] | None = None
    mandatory_specification: Literal["verified", "unverified", "failed"] | None = None
    gem_catalogue: GeMCatalogueEvidence | None = None
    single_source: SingleSourceEvidence | None = None


class ProcurementCase(BaseModel):
    tender_id: ShortText
    title: ShortText
    department: ShortText
    estimated_value: float = Field(gt=0, allow_inf_nan=False)
    procurement_method: ProcurementMethod
    publication_date: date | None = None
    bid_documents_available_date: date | None = None
    bid_opening_date: date | None = None
    bid_submission_deadline: date | None = None
    bids: list[VendorBid] = Field(default_factory=list, max_length=20)
    selected_vendor: Annotated[str, StringConstraints(strip_whitespace=True, max_length=220)] = ""
    selection_reason: Notes = ""
    documents_available: list[ShortText] = Field(default_factory=list, max_length=20)
    scope: Literal["unknown", "central_goods_standard", "other"] = "unknown"
    gem_available: bool | None = None
    gem_used: bool | None = None
    gem_purchase_mode: Literal["bid_or_auction", "other"] | None = None
    portal_notice_published: bool | None = None
    registered_suppliers_invited: int | None = Field(None, ge=0)
    exception_claimed: bool | None = None
    case_notes: Notes = ""
    recorded_evidence: CaseEvidence | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.publication_date:
            for value in (self.bid_submission_deadline, self.bid_opening_date):
                if value and value < self.publication_date:
                    raise ValueError("Bid submission and opening dates must be on or after publication.")
        if self.bid_documents_available_date and self.bid_submission_deadline:
            if self.bid_submission_deadline < self.bid_documents_available_date:
                raise ValueError("The submission deadline must be on or after bidding documents became available.")
        if self.bid_submission_deadline and self.bid_opening_date:
            if self.bid_opening_date < self.bid_submission_deadline:
                raise ValueError("Bid opening must be on or after the submission deadline.")
        return self


class AgentEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    evidence: FindingText
    finding: Literal["clear", "risk", "missing_information"]
    recommendation: FindingText
    score: int = Field(ge=0, le=100)


class CompleteAgentEvaluation(AgentEvaluation):
    evidence: GeneratedText
    recommendation: GeneratedText


class RouteConcern(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    kind: Literal["risk", "missing_information"]
    rule_id: ShortText
    issue: GeneratedText


class LegalityEvaluation(BaseModel):
    """Supporting route evidence and an independently stated concern."""

    model_config = ConfigDict(extra="forbid", strict=True)

    evidence_quote: GeneratedText | None
    concern: RouteConcern | None
    score: int = Field(ge=0, le=100)


class AgentOpinion(BaseModel):
    agent: str
    stance: Literal["clear", "review"]
    score: int
    evidence: str
    risk: str
    missing_information: str
    recommendation: str

    @classmethod
    def from_evaluation(cls, agent: str, evaluation: AgentEvaluation) -> Self:
        return cls(
            agent=agent, stance="clear" if evaluation.finding == "clear" else "review",
            score=evaluation.score, evidence=evaluation.evidence, recommendation=evaluation.recommendation,
            risk=evaluation.evidence if evaluation.finding == "risk" else "",
            missing_information=evaluation.evidence if evaluation.finding == "missing_information" else "",
        )


class Synthesis(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: GeneratedText
    recommendation: FindingText


class SynthesisDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: GeneratedText
    follow_up_index: int = Field(ge=0)


class RegulatoryReference(BaseModel):
    id: str
    title: str
    url: str
    summary: str


class RuleFinding(BaseModel):
    reference_id: str
    message: str
    action: str


class CourtVerdict(BaseModel):
    verdict: Literal["COMPLIANT", "NON_COMPLIANT", "REVIEW_REQUIRED", "INCOMPLETE"]
    constitutional_score: float | None
    score_breakdown: dict[str, int]
    critical_issues: list[RuleFinding]
    mandatory_actions: list[str]
    citizen_summary: str
    missing_information: list[str]
    risk_indicators: list[str]


class AnalysisResult(BaseModel):
    case_id: str
    agent_opinions: dict[str, AgentOpinion]
    verdict: CourtVerdict
    failed_agents: dict[str, str]
    regulatory_references: list[RegulatoryReference]
    synthesis: Synthesis | None = None


class TenderExtraction(BaseModel):
    """Facts that a tender notice can supply before a reviewer confirms applicability."""

    tender_id: ShortText | None
    title: ShortText | None
    department: ShortText | None
    estimated_value: float | None = Field(gt=0, allow_inf_nan=False)
    procurement_method: ProcurementMethod | None
    publication_date: date | None
    bid_submission_deadline: date | None
    bid_opening_date: date | None
    bids: list[VendorBid] = Field(default_factory=list, max_length=20)
    selected_vendor: ShortText | None = None
    selection_reason: FindingText | None = None
    documents_available: list[ShortText] = Field(default_factory=list, max_length=20)


class ParseTenderRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)]


class ChatRequest(BaseModel):
    case_data: ProcurementCase
    verdict_data: AnalysisResult
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class ChatResponse(BaseModel):
    answer: str
