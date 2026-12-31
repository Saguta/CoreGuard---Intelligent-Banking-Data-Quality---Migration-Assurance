# CoreGuard v1 blueprint: KYC migration assurance

## 1. Technical specification

CoreGuard checks that KYC customer records and documents moved from a legacy core banking system
to a new one are complete, accurate, correctly linked and intact. It raises traceable exceptions
and a scorecard for human review. It never approves a migration.

| Item | Decision |
| --- | --- |
| Engine | PySpark 3.5, Python 3.11 (Microsoft Fabric Runtime 1.3) |
| Storage | Delta: `saveAsTable` in Fabric, the `deltalake` package locally |
| Layers | Bronze (raw strings + lineage), Silver (typed), exceptions and scorecard (Gold) |
| Rules | Logic in `rules.py`; thresholds, code maps, requirements and severity in `configuration/rules.json` |
| Data | Synthetic only: 50 customers and about 150 documents for the demo |

## 2. Requirements

### Functional
| ID | Requirement | Status |
| --- | --- | --- |
| F1 | Ingest legacy, target and mapping files and reject unexpected schemas | Built |
| F2 | Reconcile customers through the CIF mapping | Built |
| F3 | Reconcile documents and customer-document links | Built |
| F4 | Check document files: checksum, format, openability, blur | Built |
| F5 | Check identity document validity against a fixed as-of date | Built |
| F6 | Raise exceptions with rule, severity, entity and evidence; produce a scorecard | Built |
| F7 | OCR and document-to-profile consistency | Later |
| F8 | Fuzzy customer matching with human review of ambiguous cases | Later |
| F9 | Anomaly detection, risk prediction, document classification, explainability | Later |
| F10 | Grounded AI investigation assistant | Later |
| F11 | Investigation log, remediation tracking, Power BI dashboard | Later |

### Non-functional
| ID | Requirement |
| --- | --- |
| N1 | Reproducible: fixed seed gives byte-identical data |
| N2 | No silent failures: blank or unparseable values raise exceptions; wrong schemas stop the run |
| N3 | Traceable: every exception carries batch ID, rule, entity, evidence and timestamp |
| N4 | Critical exceptions are reported separately, never averaged away |
| N5 | Target of at least 99% recall on critical defects, claimed only with measured evidence |
| N6 | Portable: the engine builds into one file for a Fabric notebook |
| N7 | Incremental processing by batch (not yet built: each run overwrites) |

## 3. Architecture

```mermaid
flowchart LR
  G[Seeded generator] --> S[Legacy, target and mapping files]
  S --> B[Bronze] --> V[Silver] --> R[Quality and reconciliation rules]
  F[Target document files] --> I[File inspection] --> R
  R --> E[quality_exceptions] --> C[migration_quality_score]
  G --> T[Ground truth] --> M[Evaluation]
  E --> M
```

The validation pipeline never reads the ground truth. Only the evaluation step compares it with
the exceptions.

Methods are kept distinct: everything built today is **deterministic validation** (blur is a fixed
sharpness threshold). Statistical anomaly detection, supervised ML, document AI and generative AI
are later layers whose outputs will be labelled as scores or suggestions, not confirmed defects.

## 4. Entity relationship model

```mermaid
erDiagram
  customer_master ||--o{ customer_document_mapping : has
  document_inventory ||--o{ customer_document_mapping : linked_by
  document_inventory ||--o| document_extraction : yields
  customer_master ||--|| migration_mapping : migrates_to
  kyc_requirements }o--o{ customer_master : applies_by_type
  quality_rules ||--o{ quality_exceptions : raises
  quality_exceptions ||--o{ investigation_log : investigated_in
  quality_exceptions }o--|| migration_quality_score : summarised_in
```

| Logical entity | Key | Today |
| --- | --- | --- |
| customer_master | source system + CIF | `silver_legacy_customers`, `silver_target_customers` |
| document_inventory | source system + document_id | `silver_legacy_documents`, `silver_target_documents` |
| customer_document_mapping | document_id + CIF | `cif` column of the inventory |
| migration_mapping | legacy_cif | `silver_customer_mapping` |
| kyc_requirements, quality_rules | customer type, rule_code | `configuration/rules.json` |
| quality_exceptions | exception_id (hash of batch, rule, entity) | Built |
| migration_quality_score | batch_id + dimension | Built |
| document_extraction, investigation_log | document_id, exception_id | Later |

Bronze tables carry `_source_file`, `_batch_id` and `_ingested_at`. Other banking domains add their
own source tables and rules and reuse the exception and scorecard tables.

## 5. Synthetic dataset design

| File | Contents |
| --- | --- |
| `legacy/customers.csv` | cif, full_name, date_of_birth, national_id, customer_type, status_code, branch_code, address |
| `target/customers.csv` | Same facts under new column names, new CIFs, translated status codes |
| `mapping/customer_mapping.csv` | legacy_cif, target_cif |
| `*/documents.csv` | document_id, cif, doc_type, file_name, sha256, issue_date, expiry_date |
| `*/files/` | PNG, JPEG and PDF documents |
| `ground_truth/defects.csv` | rule_code, entity_key |

Each customer needs an identity document, a proof of residence, and either proof of income or a
student letter. Names, the bank and the country are fictional, and every document is marked as a
synthetic specimen. The generator takes a customer count and a seed. Only the 50-customer size has
been run; the brief's 10,000 is a later scalability test.

## 6. Migration defect scenarios

Each of the 24 rules has one injected scenario, on a separate customer so expected results do not
interact. Severity and description for each rule are in `configuration/rules.json`.

| Area | Scenarios |
| --- | --- |
| Customer | missing, duplicate, blank mandatory field, wrong ID number, truncated name, wrong name, wrong date of birth, default date substituted, wrong category, wrong status translation |
| Relationship | document not migrated, required document absent in both, linked to wrong customer, orphaned, misclassified, duplicated |
| Integrity | file missing, checksum mismatch, invalid format, corrupt, blurred |
| Validity | expired identity document, missing expiry date, invalid issue date |

A root cause is reported once: a missing customer does not also raise an exception per document.

## 7. Milestones

| # | Milestone | Done when |
| --- | --- | --- |
| 1 | Deterministic slice (this release) | Generator, pipeline and scorecard; tests show injected defects found exactly and clean data raises nothing |
| 2 | Fabric deployment | Built file runs in a Fabric Lakehouse with the same exceptions as locally |
| 3 | Scale and reporting | 10,000 customers measured; Power BI dashboard on the output tables |
| 4 | OCR and matching | Document text extracted and compared with profiles; fuzzy matching with review queue |
| 5 | Machine learning | Anomaly, classification and risk models with precision, recall, F1, PR-AUC, calibration |
| 6 | AI investigation | Explanations grounded only in exception evidence |

## Limitations of milestone 1

- The 100% detection result is measured on defects written by the same author as the rules. It shows
  the rules do what was intended, not how they would perform on real migration errors.
- The blur threshold is calibrated only on generated images.
- Legacy files are not inspected, and files absent from the inventory are ignored.
- Document IDs are assumed unique and preserved by the migration.
- A wrong CIF mapping appears as several field mismatches; there is no dedicated rule for it.
- A cropped or partial image that still opens is not detected.
