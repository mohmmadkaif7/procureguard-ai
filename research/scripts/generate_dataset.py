"""Build and validate the authored, synthetic 30-case benchmark."""

import argparse
import csv
import io
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from common import CLASSES, DATASET, ProcurementCase, read_cases, read_labels

from samples import SAMPLES

GFR = "https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf"
VERSION = "GFR 2017 updated through 2026-01-31"
FIELDS = (
    "case_id", "expected_classification", "scenario", "regulatory_version", "rule_references",
    "justification", "review_status", "human_review_focus", "source_url",
)


def case(number, title, department, value, prices, notes, documents, *,
         route="open_tender", on_gem=False, available=False, portal=True, exception=False,
         mode=None, invited=None, scope="central_goods_standard", window=25,
         selected=0, reason="Lowest priced responsive offer under the published evaluation criteria."):
    case_id = f"PG-B{number:02}"
    start = date(2026, 1, 1) + timedelta(days=number % 5)
    deadline = start + timedelta(days=window) if window is not None else None
    bids = [{"vendor_name": f"B{number:02}-Supplier-{letter}", "bid_amount": price}
            for letter, price in zip("ABCDEFGH", prices, strict=False)]
    supplier = bids[selected]["vendor_name"] if isinstance(selected, int) else selected
    return ProcurementCase(
        tender_id=case_id, title=title, department=department, estimated_value=value,
        procurement_method=route, scope=scope, publication_date=start,
        bid_documents_available_date=start if deadline else None,
        bid_submission_deadline=deadline, bid_opening_date=deadline,
        bids=bids, selected_vendor=supplier, selection_reason=reason,
        documents_available=documents, gem_available=available, gem_used=on_gem, gem_purchase_mode=mode,
        portal_notice_published=portal, registered_suppliers_invited=invited,
        exception_claimed=exception, case_notes=notes,
    )


def reference(number, classification, scenario, rules, justification, review_focus=""):
    return dict(zip(FIELDS, (
        f"PG-B{number:02}", classification, scenario, VERSION, rules,
        justification, "PROVISIONAL", review_focus, GFR,
    ), strict=True))


def benchmark():
    c, n, r = CLASSES
    inputs = [
        case(1, "LED luminaires for government offices", "Central Public Works Department", 2_400_000,
             [2_280_000, 2_350_000, 2_470_000],
             "The GeM online bid was open to eligible sellers. All three passed the same published photometric and warranty criteria, including the applicable efficiency requirement. The evaluation compared rates with recent purchases; approval and award disclosure are recorded.",
             ["GeM e-bid document and log", "Technical and price comparison", "Energy rating evidence", "Award approval and notice"],
             on_gem=True, available=True, mode="bid_or_auction"),
        case(2, "Industrial laundry sorting and transport carts", "Department of Health and Family Welfare", 6_300_000,
             [6_160_000, 6_250_000, 6_340_000],
             "A qualifying alternative was unavailable on GeM. The domestic advertisement appeared only on the department website. The portal administrators confirmed no notice on GeM or GeM-CPPP. There was no publication exception. The contract has been issued.",
             ["GeM availability report", "Department notice", "Two portal verification logs", "Purchase order"],
             portal=False),
        case(3, "Corrosion-resistant culvert inspection equipment", "Ministry of Road Transport and Highways", 7_600_000,
             [7_330_000, 7_520_000, 7_700_000],
             "The equipment was unavailable on GeM. Six registered suppliers were invited and both portal notices are logged. A flood-damage memorandum says repairs cannot wait. The file holds a draft urgency certificate and does not establish whether the competent authority signed it or addressed foreseeability and additional expenditure.",
             ["GeM availability report", "Tender and invitation log", "Flood damage memo", "Draft urgency certificate", "Bid evaluation"],
             route="limited_tender", invited=6, exception=True, window=16),
        case(4, "Custom-capacity archival dehumidification units", "National Archives of India", 9_100_000,
             [8_860_000],
             "The required configuration was unavailable on GeM. The nationwide domestic advertisement and full specifications were posted on both portals and the department site. The functional qualification criteria were broad. Only one firm responded. Market comparisons show a reasonable price and the competent authority approved the award under the applicable single-tender delegation. The award was published.",
             ["GeM availability report", "National tender and publication logs", "Bid opening register", "Market comparison", "Authority approval and award notice"],
             window=26),
        case(5, "Stackable crates for mail transport", "Department of Posts", 2_900_000,
             [2_820_000, 2_860_000, 2_950_000],
             "Multiple available GeM products met the specification and delivery requirement at purchase. The buyer completed an off-GeM limited tender and records no applicable exemption. Five registered suppliers were invited and the notice and award were published.",
             ["GeM catalogue snapshot", "Invitation and dual-portal publication logs", "Bid comparison", "Order and award notice"],
             route="limited_tender", invited=5, available=True, window=18),
        case(6, "Archival polypropylene document boxes", "Ministry of Culture", 735_000,
             [718_000, 724_000, 729_000, 744_000],
             "The buyer used GeM catalogue comparison. Four responsive seller listings are in the price worksheet, but the manufacturer codes are unavailable for two. The file therefore does not establish whether three distinct manufacturers were compared. The selected seller had the lowest listed price.",
             ["GeM cart record", "Seller price worksheet", "Price reasonableness and approval note"],
             on_gem=True, available=True, mode="other", portal=None, window=None,
             reason="Lowest responsive catalogue price in the retained worksheet."),
        case(7, "Custom-width map drawer assemblies", "Survey of India", 3_200_000,
             [3_070_000, 3_180_000, 3_240_000],
             "The required dimensions were unavailable on GeM. Five registered firms received the full enquiry by email. Both portal postings are logged. Seventeen days were sufficient for these stocked assemblies. The stated fit and delivery criteria were applied to all invited bids; the evaluated award and market comparison were approved and published.",
             ["GeM availability report", "Registration and invitation logs", "GeM and GeM-CPPP receipts", "Bid evaluation", "Award approval and disclosure"],
             route="limited_tender", invited=5, window=17),
        case(8, "Wheelchair-accessible service counters", "Department of Administrative Reforms and Public Grievances", 1_360_000,
             [1_310_000, 1_330_000, 1_345_000],
             "The department placed one GeM catalogue order. The file states that no online bidding or reverse auction was conducted and no applicable exception existed. Quoted prices and the stated counter accessibility dimensions were checked before the order.",
             ["GeM catalogue comparison", "Dimension check", "GeM purchase order"],
             on_gem=True, available=True, mode="other", portal=None, window=None,
             reason="Lowest catalogue quotation meeting the counter specification."),
        case(9, "Microspectrometer calibration fixture", "Department of Higher Education", 87_000,
             [85_000],
             "The fixture was unavailable on GeM. A government research unit used a direct purchase certificate and states it meant to rely on the higher ceiling for eligible scientific buyers. The buyer notification and indent are absent, so the file cannot establish coverage or whether the item was bought for qualifying research. The order is on hold.",
             ["GeM availability report", "Direct purchase certificate", "Supplier offer"],
             route="single_source", exception=True, scope="unknown", portal=None, window=None,
             reason="Direct purchase under the stated scientific purchase ceiling."),
        case(10, "Reusable document transit cases", "Department of Revenue", 650_000,
             [628_000, 636_000, 643_000, 669_000],
             "This was a GeM catalogue comparison. The file identifies four distinct manufacturers offering the same required size, quality and delivery. The lowest responsive offer was selected, and historical rates were reviewed before approval. There was no formal advertised enquiry in this catalogue purchase.",
             ["GeM comparison of four manufacturers", "Rate reasonableness note", "Approved GeM order"],
             on_gem=True, available=True, mode="other", portal=None, window=None,
             reason="Lowest qualifying seller in the four-manufacturer comparison."),
        case(11, "Made-to-measure loading bay bumper sets", "Department of Food and Public Distribution", 2_150_000,
             [2_040_000, 2_120_000],
             "The specified goods were unavailable on GeM. Exactly three registered suppliers were invited, although the register contained seven suppliers able to supply them. The office identified no exception, sent no other invitations, posted on both portals, and issued the award.",
             ["GeM availability report", "Supplier register extract", "Three invitation emails", "Dual-portal publication log", "Award approval"],
             route="limited_tender", invited=3, window=15),
        case(12, "Special-dimension document scanning tables", "National Library of India", 5_800_000,
             [5_690_000, 5_770_000, 5_910_000],
             "The specified goods were unavailable on GeM. The full domestic notice had a 25-day window and publication on both portals and the department site. The evaluation is signed; its linked sanction record cannot be retrieved. The award status is unknown and the cover sheet records neither an approval nor a rejection.",
             ["GeM availability report", "Notice and bidding documents", "Publication logs", "Signed rate and technical comparison", "Sanction index"]),
        case(13, "Proprietary signal modules for installed pressure recorders", "Central Water Commission", 2_260_000,
             [2_170_000],
             "Market checks and the GeM availability report found no compatible module from other sources. The competent technical expert documented why alternatives cannot interface with the installed units. A completed proprietary article certificate, finance concurrence and competent approval are dated before the order, with the quotation benchmarked against prior orders.",
             ["GeM availability report", "Compatibility opinion", "Signed proprietary article certificate", "Finance concurrence and approval", "Rate comparison"],
             route="single_source", exception=True, portal=None, window=None,
             reason="Standardised spare documented as necessary for compatibility."),
        case(14, "Unassembled heavy-duty record shelving", "Department of Personnel and Training", 1_860_000,
             [1_820_000],
             "The configuration was unavailable on GeM, but a market survey identified four firms that could meet the requirements and delivery date. The officer chose a familiar supplier to save evaluation time. The record confirms the procurement was routine and no sole manufacture, emergency necessity or compatibility requirement existed. The order was issued.",
             ["GeM availability report", "Four-firm market survey", "Selection memo and purchase order"],
             route="single_source", portal=None, window=None,
             reason="Previous purchases from this supplier made processing easier."),
        case(15, "Temporary flood-protection barrier kits", "Central Water Commission", 4_900_000,
             [4_760_000],
             "A flood warning created a 48-hour delivery need and the kits were unavailable on GeM. A signed emergency approval relies on the incumbent being the only available source. A contemporaneous logistics sheet lists a second supplier with stock but leaves its dispatch lead time blank. The file lacks a timestamped confirmation of whether it could deliver. Award decision is pending.",
             ["GeM availability report", "Flood warning", "Emergency approval", "First supplier quotation", "Alternative supplier logistics sheet"],
             route="single_source", exception=True, portal=None, window=None,
             reason="Proposed source reported stock and immediate delivery."),
        case(16, "Custom quick-connect bypass pipes after a mains failure", "Central Public Works Department", 3_800_000,
             [3_690_000],
             "A sudden mains rupture threatened service to occupied buildings. The required connector sizes were unavailable on GeM. Written stock and dispatch checks found that only the selected source could deliver within the documented 18-hour restoration window. The competent authority recorded and approved that necessity before the order. Quantities covered immediate restoration, and rates were checked against recent contracts.",
             ["Failure report", "GeM availability report", "Timestamped source and delivery checks", "Emergency decision and approval", "Rate comparison and order"],
             route="single_source", exception=True, portal=None, window=None,
             reason="Only available source able to meet the recorded emergency deadline."),
        case(17, "Large-format overhead reprographic frames", "Ministry of Culture", 8_250_000,
             [7_990_000, 8_120_000, 8_200_000, 8_360_000],
             "No eligible product met the needs on GeM. Seven registered suppliers were invited and both notices were published. The recorded route choice was solely administrative convenience. The file explicitly rules out urgency, a public-interest reason against advertising, and a market limited to known sources. The department signed the award.",
             ["GeM availability report", "Invitation log", "Route decision memo", "Market survey", "Signed award"],
             route="limited_tender", invited=7, window=21),
        case(18, "Portable examination bench sets", "Department of School Education and Literacy", 6_850_000,
             [6_600_000, 6_720_000, 6_910_000],
             "The bespoke sets were unavailable on GeM. The tender and documents were posted on both portals and the department site. An audit referral points to similar firm names in the evaluation chair's outside-interest return and the vendor register. Registration identifiers are missing from the referral and the evaluation record does not show how it was resolved. Award is on hold.",
             ["GeM availability report", "Publication receipts", "Evaluation minutes", "Outside-interest return extract", "Audit referral"]),
        case(19, "Modular parcel cage trolleys", "Department of Posts", 1_000_000,
             [1_000_000, 1_014_000, 1_035_000],
             "The final consolidated order was exactly INR 1,000,000. GeM catalogue comparison covered three distinct manufacturers offering the requisite quality, specification and delivery. The equal-specification price check and award approval show the lowest qualifying offer was ordered at the benchmarked rate.",
             ["GeM three-manufacturer comparison", "Rate benchmark", "Approval and portal order"],
             on_gem=True, available=True, mode="other", portal=None, window=None,
             reason="Lowest responsive GeM catalogue offer."),
        case(20, "Precision-sized sorting trays for geological samples", "Geological Survey of India", 6_140_000,
             [5_930_000, 6_040_000, 6_090_000],
             "The required trays were unavailable on GeM. The notice, tender, and deadline were published on both portals and the department site. The platform receipt shows Supplier A's bid arrived at 15:42 after the published 15:00 close that day. There was no deadline extension or outage. Its bid was included and awarded.",
             ["GeM availability report", "Portal publication receipts", "Deadline and submission timestamps", "Bid evaluation and award"],
             reason="The price sheet ranked Supplier A first after including its submission."),
        case(21, "Cabinets for oversized survey maps", "Survey of India", 6_550_000,
             [6_390_000, 6_470_000, 6_610_000],
             "The exact goods were unavailable on GeM. The notice copy has GeM and GeM-CPPP references and the department site archive confirms its own posting. The records officer could not find the live entry for the referenced GeM-CPPP ID and the date on the screenshot is unreadable. The evaluation is complete but publication evidence is unresolved.",
             ["GeM availability report", "Tender notice and evaluation", "GeM receipt", "Undated GeM-CPPP screenshot", "Department site archive"],
             portal=None),
        case(22, "Custom-fit hydrological instrument carrying cases", "Central Water Commission", 5_000_000,
             [4_860_000, 4_940_000, 5_060_000, 5_140_000],
             "The full estimate was exactly INR 5,000,000 and the goods were unavailable on GeM. Seven registered suppliers received the limited enquiry with 20 days to reply, sufficient for the off-the-shelf inserts and simple case sizing. Both portal notices were published. The decision record shows all responsive bids were ranked by the published rule and the approved award was disclosed.",
             ["GeM availability report", "Estimate and supplier register", "Email and portal publication logs", "Bid comparison", "Approval and award disclosure"],
             route="limited_tender", invited=7, window=20),
        case(23, "Certified drop-test specimen containers", "Department of Consumer Affairs", 7_200_000,
             [6_940_000, 7_020_000, 7_130_000],
             "The required specification was unavailable on GeM. The published tender required a prescribed safety test certificate at bid close and stated that missing certificates made bids unresponsive. The selected supplier had no certificate or equivalence, as confirmed by the minutes. The office waived the condition only for that supplier after closing and signed the order.",
             ["GeM availability report", "Published eligibility terms", "Bid compliance matrix", "Waiver minutes and signed order"],
             reason="Lowest price after the committee waived the certificate for the selected bidder."),
        case(24, "GeM bid for sealable storage totes", "Department of Food and Public Distribution", 1_520_000,
             [1_461_000, 1_503_000, 1_548_000],
             "The GeM bid summary identifies Supplier A as the lowest responsive offer. The draft award instead records B24-Division-X. The case file cannot establish whether this is a trading division of Supplier A or a different entity. The buyer has paused release of the order pending the registration match.",
             ["GeM e-bid summary", "Technical comparison", "Draft award", "Supplier registry request"],
             on_gem=True, available=True, mode="bid_or_auction", selected="B24-Division-X",
             reason="Draft award refers to the supplier recorded as lowest in the comparison."),
        case(25, "Accessible height-adjustable examination desks", "Department of Empowerment of Persons with Disabilities", 3_750_000,
             [3_540_000, 3_670_000, 3_720_000, 3_850_000],
             "GeM reverse-auction invitations were published for eligible sellers. The tender disclosed adjustment and clearance dimensions, which were verified for all qualifying desks. The auction log shows the selected bid was the lowest qualifying price. The file contains benchmarking, competent approval, published award and no recorded conflicts.",
             ["GeM auction invitations and price log", "Published accessibility specifications", "Responsiveness tests", "Price check and award approval"],
             on_gem=True, available=True, mode="bid_or_auction",
             reason="Lowest final auction price meeting the published functional accessibility criteria."),
        case(26, "Custom wooden crates for inter-museum exhibits", "Ministry of Culture", 2_440_000,
             [2_305_000, 2_420_000, 2_490_000],
             "The exact specification was unavailable on GeM. Five registered suppliers received the enquiry and both portals published it. The signed internal investigation found that the committee chair had an undisclosed paid business arrangement with the selected bidder while casting the deciding vote. The chair's filed declaration explicitly stated there was no relationship. The award was issued.",
             ["GeM availability report", "Invitation and publication logs", "Conflict declaration", "Signed investigation and voting records", "Issued award"],
             route="limited_tender", invited=5, window=19),
        case(27, "Replacement reference clock board for installed display controllers", "Ministry of Information and Broadcasting", 1_460_000,
             [1_390_000],
             "The required board is unavailable on GeM. A distributor says the proposed firm is the only manufacturer and a signed proprietary article certificate relies on that statement. A second manufacturer has published data for an apparently equivalent board, but the file contains no interoperability decision. The order is on hold.",
             ["GeM availability report", "Distributor quotation and exclusivity statement", "Signed proprietary article certificate", "Alternative data sheet"],
             route="single_source", exception=True, portal=None, window=None,
             reason="The sole manufacturer was identified from the distributor's statement."),
        case(28, "Dedicated mechanical calibration cassette", "India Meteorological Department", 2_880_000,
             [2_790_000],
             "The GeM availability report confirms that the specified cassette is unavailable. An engineering note and documented market survey establish that the required cassette is manufactured by just one firm, and that other systems cannot perform the required calibrated measurement. The signed proprietary article certificate includes finance concurrence and competent approval before ordering. The department benchmarked the price against its previous purchase.",
             ["GeM availability report", "Market and engineering reports", "Proprietary article certificate and approvals", "Price benchmark"],
             route="single_source", exception=True, portal=None, window=None,
             reason="Technical and market evidence identifies a sole manufacturer for the cassette."),
        case(29, "Consolidated supply of thermal paper rolls", "Department of Revenue", 1_280_000,
             [1_251_000, 1_266_000, 1_302_000],
             "A single requisition and concurrent delivery requirement totalled INR 1,280,000. The buyer placed four same-day GeM catalogue orders against that demand. The signed note states the purpose of dividing the orders was to stay below the online-bid threshold. No auction, online bidding or relevant exception applied.",
             ["Consolidated requisition", "Four order confirmations", "Catalogue comparisons", "Order division memo"],
             on_gem=True, available=True, mode="other", portal=None, window=None,
             reason="Lowest responsive catalogue listing used for all four orders."),
        case(30, "Room air conditioners for government records offices", "Ministry of Parliamentary Affairs", 1_780_000,
             [1_690_000, 1_740_000, 1_800_000],
             "The GeM tender specified the applicable BEE star rating and recorded equal technical evaluation. The selected variant's rating certificate has a model suffix different from the bid. The vendor says the supplied model is covered by the same certificate family, but the rating register linkage is unresolved. The draft purchase order has been held.",
             ["GeM notice and e-bid log", "Bid comparison", "Rating certificate and disputed variant list", "Draft award"],
             on_gem=True, available=True, mode="bid_or_auction"),
    ]
    labels = [
        reference(1, c, "GeM advertised online bid", "144; 149(iii)-(iv)", "Above INR 10 lakh, the buyer used competitive GeM bidding, applied disclosed requirements and documented rate reasonableness and approval."),
        reference(2, n, "Advertised tender without portal notices", "161(i)-(ii)", "This above-threshold tender lacked both mandatory portal publications. The department website posting does not meet the portal requirements."),
        reference(3, r, "Above-threshold limited tender and urgency", "162(i); 162(iii)(a); 162(iv)", "Urgency may permit the route but the evidence does not establish competent certification or the required supporting reasons.", "Verify the dated certificate and the records of urgency, foreseeability and additional expenditure."),
        reference(4, c, "One bid in advertised tender", "144; 161; 173(xx)-(xxi)", "One submission can be valid given adequate public notice and time, nonrestrictive criteria and market-consistent prices. The approval uses the single-tender delegation."),
        reference(5, n, "Off-GeM limited tender", "147; 149", "GeM availability is explicit and no exception applies. The completed outside-GeM purchase breaches the GeM mandate."),
        reference(6, r, "GeM manufacturer count", "149(ii)", "The catalogue method requires at least three distinct manufacturers for this value. Four seller listings alone cannot establish that requirement.", "Verify manufacturers using item identifiers and the comparison record."),
        reference(7, c, "Ordinary limited tender", "144; 149; 150; 162(i) and (iv)", "Value is below the limited-tender ceiling. Five registered suppliers were invited, publication and sufficient time were recorded and the award followed disclosed criteria."),
        reference(8, n, "Above-threshold GeM catalogue order", "149(iii)", "An INR 13.6 lakh ordinary GeM order used catalogue comparison. The record establishes that required online bidding or reverse auction was absent."),
        reference(9, r, "Scope of scientific purchase exception", "149; 154 and scientific-buyer proviso; 155", "The direct purchase exceeds the ordinary ceiling. Eligibility for the higher scientific purchase ceiling depends on buyer coverage and research purpose, both unresolved.", "Verify the buyer's notified status, purpose, purchase certificate and alternative Rule 155 route if required."),
        reference(10, c, "GeM comparison across four manufacturers", "144; 149(ii) and (vii)", "For this band the record shows a lowest qualifying GeM offer selected from four different manufacturers with evidence of rate reasonableness."),
        reference(11, n, "Insufficient registered invitations", "150; 162(i)", "Only three suppliers were invited under ordinary limited tender, where the rule requires more than three."),
        reference(12, r, "Missing award sanction record", "144(viii); 145; 161", "Publication and evaluation evidence is present but the available file cannot establish expenditure sanction or whether an award was issued.", "Reconcile the approval reference and confirm approval and order timing."),
        reference(13, c, "Single-source standardisation", "149; 166(iii) and PAC note", "The competent technical justification confirms compatibility necessity. The required certificate, finance concurrence and competent approval predate the purchase."),
        reference(14, n, "Single source without permitted grounds", "144; 166(i)-(iii)", "The record affirmatively excludes all stated single-source grounds and documents several qualified sources. Administrative convenience does not supply a Rule 166 ground."),
        reference(15, r, "Emergency source necessity uncertain", "166(ii)", "Emergency timing and approval are documented but one plausible alternative source has unresolved delivery capability. Particular-source necessity is uncertain.", "Verify contemporaneous stock and dispatch capability for the alternative and reconcile the approval rationale."),
        reference(16, c, "Emergency single-source purchase", "144(vii)-(viii); 149; 166(ii)", "A sudden emergency, necessity of this specific source, recorded reasons and competent approval before ordering are documented. The order is limited to immediate restoration."),
        reference(17, n, "Above-threshold limited tender without exception", "161(i); 162(iii)", "This value exceeds the ordinary limited-tender ceiling and the file affirmatively excludes all applicable above-threshold grounds."),
        reference(18, r, "Unverified potential conflict of interest", "144; 175(1)(ii)", "The audit referral could indicate a material conflict but the current evidence does not establish whether the interests are linked to the selected supplier.", "Verify registry identities and the evaluator's disclosure and recusal records."),
        reference(19, c, "Exact GeM catalogue ceiling", "149(ii) and (viii)", "The consolidated order is at the inclusive INR 10 lakh comparison ceiling. The file shows a lowest qualifying offer compared with two other manufacturers."),
        reference(20, n, "Late bid awarded in advertised tender", "144; 165", "The bid arrived after the specified close and should have been excluded. The recorded award relied on that late bid."),
        reference(21, r, "Conflicting portal publication evidence", "161(i)-(ii)", "The referenced portal posting is materially uncertain. The evidence neither confirms the required GeM-CPPP publication nor establishes its absence.", "Obtain a time-stamped GeM-CPPP receipt and verify document availability."),
        reference(22, c, "Exact limited-tender ceiling", "149; 161(i); 162(i) and (iv)", "Rule 162 includes INR 50 lakh and is an express exception in Rule 161(i). The case documents seven invitations, required publication, adequate time and a recorded award."),
        reference(23, n, "Selective waiver of bidder eligibility", "144(v)-(vi); 173(xii) and (xvi)", "A mandatory published condition was waived selectively after bid close and the record establishes award to an ineligible bidder."),
        reference(24, r, "Selected supplier identity mismatch", "144(v)-(viii); 149(iii)", "The draft award's identity differs from the responsive bid. Trading-name equivalence and intended recipient require verification.", "Match GeM seller and business registration IDs before release."),
        reference(25, c, "GeM reverse auction and accessibility", "144(i)-(iii) and (v)-(viii); 149(iii)-(iv)", "The published accessible dimensions were applied consistently and a documented GeM reverse auction selected the lowest qualifying price."),
        reference(26, n, "Confirmed undisclosed evaluator conflict", "144; 175(1)(i)(e) and (h); 175(1)(ii)", "The investigation establishes a procurement-related business tie capable of affecting the decision, an affirmative false declaration and participation in the deciding vote."),
        reference(27, r, "Contested sole manufacture", "149; 166(i) and PAC note", "New product evidence casts material doubt on the certificate's sole-manufacturer premise without confirming a viable alternative.", "Assess the alternative board and revisit the sole-manufacturer evidence."),
        reference(28, c, "Documented sole manufacturer", "144(vii)-(viii); 149; 166(i) and PAC note", "The record establishes sole manufacture and has a completed pre-order certificate, finance concurrence, competent approval and rate benchmarking."),
        reference(29, n, "Piecemeal ordering to avoid GeM competition", "149(iii) and (viii)", "The documented intent was to split one demand above INR 10 lakh to avoid GeM competition. The consolidated demand was subject to the competitive route."),
        reference(30, r, "Unresolved energy-rating evidence", "144(vi); 149(iii); 173(xii) and (xvii)", "The tender makes energy rating material, but the certificate linkage to the selected variant is unresolved. The file does not establish that the variant fails the rating.", "Verify the exact model and suffix against the applicable rating register."),
    ]
    return inputs, labels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the saved dataset without writing.")
    parser.add_argument("--output-dir", type=Path, default=DATASET)
    args = parser.parse_args()
    cases, labels = benchmark()
    pilot = read_cases(DATASET / "pilot_cases.json")
    pilot_labels = read_labels(DATASET / "pilot_reference_labels.csv", pilot)
    demo_ids = {sample["tender_id"] for sample in SAMPLES.values()}
    assert len(cases) == len({item.tender_id for item in cases}) == 30
    assert not {item.tender_id for item in cases} & (set(pilot_labels) | demo_ids)
    assert not set(pilot_labels) & demo_ids
    assert Counter(row["expected_classification"] for row in labels) == dict.fromkeys(CLASSES, 10)
    assert Counter(row["expected_classification"] for row in pilot_labels.values()) == dict.fromkeys(CLASSES, 1)

    case_path = args.output_dir / "benchmark_cases.json"
    label_path = args.output_dir / "reference_labels.csv"
    case_payload = [item.model_dump(mode="json", exclude_none=True, exclude_defaults=True) for item in cases]
    if args.check:
        assert cases == read_cases(case_path)
        assert {row["case_id"]: row for row in labels} == read_labels(label_path, cases)
    else:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        case_text = json.dumps(case_payload, indent=2, ensure_ascii=False) + "\n"
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(labels)
        label_text = stream.getvalue()
        for path, content in ((case_path, case_text), (label_path, label_text)):
            if path.exists() and path.read_text(encoding="utf-8-sig") != content:
                raise FileExistsError(f"{path} differs from the draft. Generate into a new directory.")
        case_path.write_text(case_text, encoding="utf-8")
        label_path.write_text(label_text, encoding="utf-8-sig")
    print("Validated 30 distinct benchmark cases and three separate pilot cases.")


if __name__ == "__main__":
    main()
