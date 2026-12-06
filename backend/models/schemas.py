from datetime import date
from enum import Enum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=220)]
FindingText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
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


class AgentConcern(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    kind: Literal["risk", "missing_information"]
    detail: FindingText


class AgentEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    evidence: FindingText
    concerns: list[AgentConcern] = Field(max_length=2)
    recommendation: FindingText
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
            agent=agent, stance="review" if evaluation.concerns else "clear",
            score=evaluation.score, evidence=evaluation.evidence, recommendation=evaluation.recommendation,
            risk=" ".join(item.detail for item in evaluation.concerns if item.kind == "risk"),
            missing_information=" ".join(
                item.detail for item in evaluation.concerns if item.kind == "missing_information"
            ),
        )


class Synthesis(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: FindingText
    recommendation: FindingText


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
