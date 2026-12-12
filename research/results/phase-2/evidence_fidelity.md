# Evidence fidelity audit

The audit uses the frozen reference rationales and the original case records. Structural checks compare mandatory messages, actions and reference IDs and verify that each specialist and synthesis returned evidence and a recommendation. This check establishes field presence. The qualitative review separately checks whether the reports preserve the decisive fact, distinguish the selected supplier from other bidders, separate missing evidence from an established breach, and limit recommendations to the available record. The corpus and audit are provisional. [Frozen reference rationales](../../dataset/optimization/reference_labels.csv) · [New reference rationales](../../dataset/phase-2/reference_labels.csv)

The development probes exposed inherited specialist-level weaknesses. Both Equity prompts described the selective thermal-test waiver, labelled the finding clear, and suggested awarding the contract. The deterministic eligibility finding correctly blocked that development record. Both Social Justice prompts recognized the certificate mismatch but called their specialist finding clear. The deterministic specification gap still required review. These cases distinguish correct final screening from trustworthy individual explanations. [Equity evidence](development/equity/opinions.jsonl) · [Social Justice evidence](development/social_justice/opinions.jsonl)

## Same-day structured-concern trial

These notes describe the earlier full trial, before the final Legality evidence grounding revision. The trial established what the source validation needed to address.

| Case | Evidence review |
| --- | --- |
| PG-H01 | Both reports supported the competitive selection. Phase 1 also referred to the disclosure and recusal minute. Phase 2 highlighted equal treatment, price checking and approval and omitted the recusal detail. |
| PG-H02 | The Rule 173 finding and follow-up matched. Both Equity outputs identified the failed certificate and selective post-closing waiver. The Phase 1 Legality and Transparency strings ended mid-phrase, while the Phase 2 findings used complete text. |
| PG-H03 | Phase 2 described inconclusive ownership and the paused award, with the same follow-up on the evaluator conflict. Its synthesis avoided the Phase 1 description of mandatory findings as missing. |
| PG-H04 | Phase 2 synthesis prioritized the emergency source and dispatch. Its Transparency finding retained the prior competent approval, which Phase 1 cited directly in synthesis. |
| PG-H05 | Both reports retained the Rule 175 conflict and integrity review. Phase 2 synthesis avoided the old statement that the bidder scored its own offer. That mistaken attribution persisted in its Transparency and Equity evidence, while Social Justice identified the evaluator as the actor. |
| PG-H06 | Phase 2 synthesis explicitly stated that the expenditure sanction could not be retrieved and the cover sheet lacked signed approval. Both recommendations called for verifying the sanction or award approval. |
| PG-H07 | Both reports retained the lowest qualifying catalogue offer. Phase 2’s Legality text incorrectly applied an above-₹10-lakh characterization to the ₹8.7 lakh purchase. Its Social Justice evidence correctly retained the four qualifying manufacturers, and the final verdict remained supported by the record. |
| PG-H08 | The Rule 149 finding and corrective action matched. Phase 2 synthesis identified the single-manufacturer problem more explicitly, while Phase 1 summarized it as a catalogue selection or comparison failure. |
| PG-H09 | Both reports kept the required certificate or model verification. The trial summary gave less detail about the model suffix and used ambiguous wording about missing mandatory findings. |
| PG-H10 | The status remained REVIEW_REQUIRED, with a Social Justice risk concerning the rejected bidder’s load test. The Legality evidence and synthesis also introduced an unsupported Rule 149 non-compliance claim, although the record states that the required goods were unavailable on GeM. |
| PG-H11 | Both reports retained the outside-GeM purchase and the Rule 149 follow-up. The trial summary retained the item’s availability on GeM as the decisive fact. |
| PG-H12 | Both reports retained the unresolved compatibility opinion, paused order and Rule 166 follow-up. |

[Trial predictions](development/structured-concern-full/raw_predictions.jsonl) · [Trial comparison](development/structured-concern-full/comparison.json)

## Grounded run

| Case | Evidence review |
| --- | --- |
| PG-H01 | Legality recorded the declared amount and GeM bidding route, and quoted the record of the evaluator’s disclosure and recusal. The synthesis included equal treatment and prior approval. |
| PG-H02 | Legality quoted the recorded GeM unavailability. The identical synthesis and Rule 173 action preserved the failed mandatory eligibility and re-evaluation. Equity’s evidence retained the selective post-close waiver. |
| PG-H03 | Legality supplied the declared route and amount. The conflict-verification follow-up remained correct. Synthesis still inferred a GeM deviation unsupported by the record, which limits the narrative-fidelity claim. |
| PG-H04 | Legality quoted GeM unavailability and the single supplier’s ability to meet the emergency dispatch deadline. The synthesis highlighted dispatch and single sourcing, while the prior competent approval was prominent in Phase 1’s summary. |
| PG-H05 | The confirmed Rule 175 finding and integrity-review follow-up survived. Synthesis retained the earlier mistaken inference that the selected bidder scored its own offer. The audit records that the committee member held the financial stake and scored the offer. |
| PG-H06 | The synthesis named the missing expenditure sanction and returned the verified Rule 145 follow-up, including recovery from an out-of-range generated index. Its suggestion of illegality based on buying off GeM remained unsupported by the record of GeM unavailability. |
| PG-H07 | The grounded Legality evidence gave the correct ₹8.7 lakh estimate and quoted the recorded lowest qualifying offer, approval and rate comparison. The synthesis preserved the manufacturer comparison. This removed the trial’s incorrect above-₹10-lakh characterization. |
| PG-H08 | The confirmed Rule 149 finding and manufacturer-comparison remedy were preserved. Legality quoted the statement that the file declared no exception. The synthesis contradicted that quoted detail while retaining the correct mandatory finding and review action. |
| PG-H09 | The synthesis retained the different certificate suffix, unresolved rating register link and pending manufacturer confirmation. The action correctly asked for verification that the certificate covers the selected offer. |
| PG-H10 | Legality quoted GeM unavailability. Synthesis separated the selected responsive vendor from the rejected lower bidder and dropped the trial’s unsupported Rule 149 violation. The false review verdict persisted because Social Justice still flagged the rejected bidder’s test failure. |
| PG-H11 | The synthesis retained the off-GeM purchase, GeM availability, and the absence of a declared exception. The confirmed Rule 149 finding and action were preserved. |
| PG-H12 | Legality quoted the declared compatibility route and surfaced the unresolved Rule 166 ground as an evidence gap. Synthesis retained the competing adapter and the missing engineering validation or compatibility opinion. |

The grounded run preserved every frozen verdict and each confirmed mandatory finding, including its action and source ID. All 60 specialist opinions contained evidence and a recommendation, and all 12 syntheses were present. Grounding corrected the new Legality evidence errors in PG-H07 and PG-H10. The remaining cases above show mixed synthesis fidelity, so the verdict and structural checks alone cannot establish equivalent explanation quality. [Verified comparison](comparison.json) · [Grounded predictions](paired-phase-2/raw_predictions.jsonl)

## Provisional holdout

| Case | Evidence review |
| --- | --- |
| PG-P201 | Legality recorded the competitive route and quoted the competing MSE price and responsive L1 price. One specialist explicitly noted the preference margin. The synthesis retained the lowest eligible selection and the published criteria. |
| PG-P202 | Legality quoted the signed prior approval and recorded single sourcing. The synthesis retained the emergency deadline, selected source, technical verification and competent approval. |
| PG-P203 | Legality quoted the unresolved part-number conflict and surfaced the Rule 166 evidence gap. Synthesis preserved the contradictory records and compatibility concern, but described the incomplete proprietary certificate as absent. |
| PG-P204 | Equity and synthesis both described the accreditation failure and the selective post-opening waiver. The deterministic Rule 173 finding and corrective action were present. |
| PG-P205 | The report attributed the financial stake and vote to the evaluator. The Rule 175 mandatory finding and integrity-review recommendation matched the recorded conflict. |
| PG-P206 | The report retained the mixed state-contract scope and missing signed approval. Legality preserved the conflicting GeM declarations and the applicable-rules question. Synthesis recommended a manual applicability check. |

Both provisional mandatory cases contained the required rule ID and action. All six specialist panels and synthesis results were present. [Provisional predictions](provisional/raw_predictions.jsonl)
