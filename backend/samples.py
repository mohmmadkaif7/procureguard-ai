"""Fictional demonstrations with explicit facts for the checks in scope."""

SAMPLES = {
    "violation": {
        "tender_id": "PG-2026-001",
        "title": "Computer equipment for government schools",
        "department": "Ministry of Education",
        "estimated_value": 6_000_000,
        "procurement_method": "limited_tender",
        "scope": "central_goods_standard",
        "publication_date": "2026-01-05",
        "bid_submission_deadline": "2026-01-15",
        "bid_opening_date": "2026-01-15",
        "gem_available": True,
        "gem_used": False,
        "portal_notice_published": False,
        "registered_suppliers_invited": 2,
        "exception_claimed": False,
        "bids": [
            {"vendor_name": "ABC Technologies", "bid_amount": 5_800_000, "is_msme": False},
            {"vendor_name": "XYZ Computers", "bid_amount": 6_200_000, "is_msme": True},
        ],
        "selected_vendor": "ABC Technologies",
        "selection_reason": "Lowest quoted amount.",
        "documents_available": ["Tender notice"],
        "case_notes": "Two suppliers were directly invited. The early draft evaluation was not finalized. No route exemption was sought.",
    },
    "compliant": {
        "tender_id": "PG-2026-002",
        "title": "Energy-efficient desktop computers",
        "department": "Ministry of Finance",
        "estimated_value": 1_500_000,
        "procurement_method": "open_tender",
        "scope": "central_goods_standard",
        "publication_date": "2026-01-02",
        "bid_documents_available_date": "2026-01-02",
        "bid_submission_deadline": "2026-01-27",
        "bid_opening_date": "2026-01-27",
        "gem_available": True,
        "gem_used": True,
        "gem_purchase_mode": "bid_or_auction",
        "portal_notice_published": True,
        "exception_claimed": False,
        "bids": [
            {"vendor_name": "ServicePro Systems", "bid_amount": 1_400_000, "is_msme": True, "technical_score": 95},
            {"vendor_name": "TechCare Solutions", "bid_amount": 1_550_000, "is_msme": False, "technical_score": 90},
            {"vendor_name": "Indus Digital", "bid_amount": 1_600_000, "is_msme": False, "technical_score": 91},
        ],
        "selected_vendor": "ServicePro Systems",
        "selection_reason": "Lowest priced technically responsive bid, using the criteria stated in the notice.",
        "documents_available": [
            "GeM online bid notice and public posting log", "Technical evaluation and financial comparison",
            "GeM price reasonableness record", "Competent authority award approval",
            "Udyam verification record", "Energy rating and e-waste take-back terms", "Supplier labour compliance declaration",
        ],
        "case_notes": (
            "Ordinary domestic GeM competition was open to all eligible sellers. The notice, criteria and award summary "
            "were published on GeM and GeM-CPPP. The same disclosed criteria were applied to all three responsive bids. "
            "The selected firm was verified against the Udyam register and its INR 1,400,000 bid was already L1. "
            "MSE price matching did not apply because L1 was an eligible MSE. The committee recorded price reasonableness "
            "and conflicts. The competent authority signed the award approval. Energy and take-back terms were recorded. "
            "The supplier signed the labour standards declaration. This supply-only case has no on-site labour or reported "
            "accessibility, environmental or labour incidents."
        ),
    },
    "emergency": {
        "tender_id": "PG-2026-003",
        "title": "Urgent replacement medical equipment",
        "department": "Ministry of Health and Family Welfare",
        "estimated_value": 8_500_000,
        "procurement_method": "single_source",
        "scope": "central_goods_standard",
        "publication_date": "2026-01-20",
        "gem_used": False,
        "exception_claimed": True,
        "bids": [{"vendor_name": "MediCorp India", "bid_amount": 8_200_000}],
        "selected_vendor": "MediCorp India",
        "selection_reason": "Emergency replacement following equipment failure.",
        "documents_available": ["Emergency declaration", "Supplier quotation"],
        "case_notes": "The case file does not include signed competent authority approval or a GeM availability record.",
    },
}
