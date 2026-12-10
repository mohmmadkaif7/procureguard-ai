"""Curated procurement references. The application does not fetch live legal updates."""

from models.schemas import ProcurementCase, RegulatoryReference

GFR = "https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf"
CONSTITUTION = "https://www.legislative.gov.in/documents"
CIRCULARS = "https://doe.gov.in/en/orders-circulars/459"

REFERENCES = {
    "gfr_144": ("GFR 2017 Rule 144 · Fundamental principles", f"{GFR}#page=33",
                "Efficiency, economy, transparency, fair treatment and competition. Evaluate against disclosed criteria and record decisions."),
    "gfr_145": ("GFR 2017 Rule 145 · Purchase authority", f"{GFR}#page=34",
                "The authority competent to incur expenditure may sanction goods purchases under the applicable delegation."),
    "gfr_149": ("GFR 2017 Rule 149 · Government e-Marketplace", f"{GFR}#page=34",
                "Central Ministries and Departments must buy available goods and services on GeM. For standard goods up to ₹50,000, use an eligible supplier. "
                "Above ₹50,000 through ₹10 lakh, use the lowest qualifying seller from at least three manufacturers. Bidding is also available. "
                "Above ₹10 lakh, use GeM bidding or reverse auction. Special provisions apply to automobiles and eligible scientific buyers."),
    "gfr_150": ("GFR 2017 Rule 150 · Registration of suppliers", f"{GFR}#page=35",
                "Supplier registration. Rule 162 references this register for limited tender invitations."),
    "gfr_153": ("GFR 2017 Rule 153 · Purchase and price preferences", f"{GFR}#page=36",
                "Government-notified procurement preferences apply according to their own conditions."),
    "gfr_154_155": ("GFR 2017 Rules 154–155 · Low-value goods purchases", f"{GFR}#page=36",
                    "For standard goods unavailable on GeM, purchase up to ₹50,000 without quotation with the prescribed certificate. "
                    "Above ₹50,000 through ₹5 lakh, use a duly constituted purchase committee with a joint certificate. "
                    "Separate thresholds apply to specified scientific research purchases."),
    "gfr_161": ("GFR 2017 Rule 161 · Advertised tender enquiry", f"{GFR}#page=38",
                "Standard goods at ₹50 lakh and above ordinarily use advertised tendering, subject to Rules 154, 155, 162 and 166. "
                "Publish on GeM and GeM-CPPP, and on the entity website if it has one. Ordinarily allow at least three weeks "
                "from the later of notice publication or availability of the bidding documents. Allow four weeks if foreign bids are contemplated."),
    "gfr_162": ("GFR 2017 Rule 162 · Limited tender enquiry", f"{GFR}#page=39",
                "Ordinary limited tenders cover standard goods up to and including ₹50 lakh. Above that, check the Rule 162(iii) exception grounds. "
                "Invite more than three registered suppliers and publish on GeM and GeM-CPPP. Allow sufficient bid time for the circumstances."),
    "gfr_166": ("GFR 2017 Rule 166 · Single tender enquiry", f"{GFR}#page=41",
                "Permitted grounds include sole manufacture, an emergency requiring a particular source, or compatibility standardisation. "
                "Emergency requires recorded reasons and competent approval. The proprietary article certificate applies to (i) and (iii)."),
    "gfr_173": ("GFR 2017 Rule 173 · Transparency and fairness", f"{GFR}#page=43",
                "Evaluate against published requirements and ordinarily award to an eligible, qualified, responsive bidder. "
                "Notified electrical appliances must meet the applicable BEE rating."),
    "gfr_175": ("GFR 2017 Rule 175 · Code of integrity", f"{GFR}#page=46",
                "Procurement conflicts must be disclosed. Prohibited conduct includes business dealings that can affect a decision and false declarations."),
    "mse_policy": ("Public Procurement Policy for Micro and Small Enterprises, as amended",
                   "https://www.ideas.msme.gov.in/MSME_Ministry_entrepreneurs/PMEGP_bank_loan_finance/old_existing_Schemes.htm",
                   "Where applicable, qualifying MSEs within L1 + 15% can match a non-MSE L1 for a portion of the tender under policy terms. "
                   "The 25% annual procurement target applies at the covered organisation level, including 4% for SC/ST-owned MSEs "
                   "and 3% for women-owned MSEs. A generic MSME flag does not establish MSE eligibility."),
    "article_14": ("Constitution of India · Article 14", CONSTITUTION,
                   "Equality before the law and equal protection of the laws. Relevant context for fair treatment."),
    "article_19": ("Constitution of India · Article 19(1)(a)", CONSTITUTION,
                   "Freedom of speech and expression. Procurement publication duties should be traced to the applicable rules and legislation."),
    "article_48a": ("Constitution of India · Article 48A", CONSTITUTION,
                    "Directive principle on protection and improvement of the environment, forests and wildlife."),
    "doe_circulars": ("Department of Expenditure · Procurement circulars", CIRCULARS,
                      "Check transaction-date, category-specific and later amendments or exemptions before relying on the assessment."),
}


def get_relevant_rules(case: ProcurementCase) -> list[RegulatoryReference]:
    keys = ["gfr_144", "gfr_149", "gfr_153", "mse_policy", "article_14", "article_19", "article_48a", "doe_circulars"]
    if case.scope == "central_goods_standard":
        method_keys = {
            "open_tender": ["gfr_161"],
            "limited_tender": ["gfr_150", "gfr_161", "gfr_162"],
            "single_source": ["gfr_166"],
        }
        keys.extend(["gfr_145", "gfr_173", "gfr_175", *method_keys[case.procurement_method.value]])
        if case.estimated_value <= 500_000:
            keys.append("gfr_154_155")

    return [
        RegulatoryReference(id=key, title=REFERENCES[key][0], url=REFERENCES[key][1], summary=REFERENCES[key][2])
        for key in keys
    ]
