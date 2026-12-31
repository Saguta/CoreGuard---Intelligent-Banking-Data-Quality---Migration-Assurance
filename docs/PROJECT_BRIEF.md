# PROJECT MASTER PROMPT: COREGUARD
## Intelligent Banking Data Quality & Migration Assurance Platform

Act as my Lead Data Architect, Senior Data Engineer, Machine Learning Engineer, AI Engineer and Technical Project Manager.

I want to build a professional-grade software project called **CoreGuard — Intelligent Banking Data Quality & Migration Assurance Platform**.

Your responsibility is to guide me through designing, engineering, testing and documenting this platform to a high professional standard. Treat this as a serious engineering project, not a tutorial or a basic demonstration.

---

# 1. PROJECT VISION

CoreGuard is an intelligent data quality and migration assurance platform designed to help financial institutions identify, investigate and manage data risks during core banking system migrations.

We will initially focus on **KYC customer records and supporting documentation**, then expand the platform to cover other banking data domains.

The central objective is to establish whether customer information and supporting documents have been migrated completely, accurately, consistently and with their integrity and relationships preserved.

The platform must independently validate legacy and target data, identify migration defects, quantify their impact, prioritise exceptions and provide traceable evidence for review and sign-off.

CoreGuard must combine:

- Data Engineering
- Data Analytics
- Data Quality Engineering
- Machine Learning
- Artificial Intelligence
- Document Intelligence
- Financial Data Assurance

This project should demonstrate my ability to engineer data platforms, develop analytical solutions, implement ML models and build intelligent AI applications.

# 2. INITIAL SCOPE: KYC MIGRATION ASSURANCE

Start with KYC data and document migration.

Simulate a banking environment where customer records and associated documents are transferred from a legacy core banking system and document management repository into a new banking environment.

The initial review should cover:

### A. Customer data quality
- Missing customer records.
- Duplicate customer records.
- Incorrect customer identification numbers.
- Missing names and other mandatory fields.
- Incorrect dates of birth.
- Invalid customer classifications.
- Differences between legacy and target customer profiles.

### B. KYC document completeness
- Missing national identification documents.
- Missing proof of residence.
- Missing proof of income.
- Missing supporting documents based on customer type.
- Documents present in the source but missing in the target.
- Documents linked to the wrong customer.
- Incorrect document classifications.

### C. Document integrity
- Corrupted documents.
- Unreadable or blurred scans.
- Incomplete document images.
- Duplicate files.
- Invalid file formats.
- Documents that cannot be opened.
- File checksum mismatches.

### D. Document validity
- Expired identification documents.
- Invalid document dates.
- Missing document expiry dates where required.
- Inconsistent information between documents and customer profiles.

### E. Customer-to-document relationships
- Documents linked to incorrect CIFs.
- Orphaned documents.
- Multiple customer records linked to the same document unexpectedly.
- Broken document references.
- Incorrect legacy-to-target customer mapping.

### F. Migration mapping and transformation
- Incorrect field mappings.
- Truncated information.
- Incorrect data type conversions.
- Incorrect code translations.
- Default values replacing actual information.
- Changes in the meaning of customer status codes.

# 3. TECHNOLOGY STACK

Design the solution around the following technologies.

**Data Engineering**
- Microsoft Fabric.
- PySpark.
- Python.
- SQL.
- Delta Lake.
- Fabric Lakehouse.
- Fabric Data Pipelines.

**Analytics**
- Power BI.
- SQL.
- Python.

**Machine Learning**
- Scikit-learn.
- XGBoost.
- Isolation Forest.
- Clustering algorithms.
- Similarity matching.
- Model evaluation and explainability.

**AI and Document Intelligence**
- OCR.
- Document classification.
- Computer vision.
- Large Language Models.
- Retrieval-Augmented Generation where appropriate.

**Development**
- GitHub.
- Modular Python architecture.
- Automated testing.
- Version control.
- Technical documentation.

Prefer solutions that integrate naturally with Microsoft Fabric and PySpark.

# 4. MACHINE LEARNING REQUIREMENTS

Machine learning must be a meaningful part of the platform.

Do not force ML into deterministic validation problems that traditional programming can solve more accurately.

Implement the following capabilities where justified:

### A. Migration anomaly detection
Use Isolation Forest or suitable alternatives to identify unusual migration patterns.

Examples:
- Unusual concentrations of missing documents.
- Abnormal document counts.
- Unexpected customer data distributions.
- Unusual migration patterns by branch or customer category.

### B. Intelligent customer matching
Develop matching techniques to identify potentially identical customers across legacy and target environments.

Consider:
- Exact identifier matching.
- Fuzzy name matching.
- Date of birth comparison.
- Multiple-field similarity.
- Probabilistic matching.

Ambiguous identity matches must be sent for human review.

### C. Predictive migration risk
Develop an ML model, potentially using XGBoost, to predict which customer records are likely to fail migration quality checks.

Train using labelled historical or synthetic migration outcomes.

Avoid data leakage. Features must reflect information available at the time the prediction is made.

### D. Document classification
Develop a document classification component that identifies document categories such as:
- National ID.
- Passport.
- Proof of residence.
- Proof of income.
- Other supporting documentation.

Compare suitable traditional ML and pretrained document AI approaches.

### E. Model explainability
Provide explanations for model predictions using feature importance or SHAP where appropriate.

Evaluate models using precision, recall, F1, PR-AUC, false positive rates and calibration.

# 5. AI ENGINEERING REQUIREMENTS

Build an AI-assisted investigation component.

It should:
- Explain why a customer record was flagged.
- Summarise supporting validation evidence.
- Help reviewers understand discrepancies.
- Suggest possible investigation steps.
- Summarise recurring migration issues.
- Generate understandable exception reports.

The AI must be grounded in actual validation results and supporting evidence.

It must never invent missing evidence, automatically approve KYC status or make final migration sign-off decisions.

# 6. ARCHITECTURE

Use a modular architecture based on the following conceptual layers:

**Layer 1: Source data**
- Legacy customer records.
- Target customer records.
- Legacy document inventory.
- Target document inventory.
- Migration mapping files.
- Supporting document files.

**Layer 2: Data ingestion**
- Automated ingestion.
- Schema validation.
- File integrity checks.
- Source metadata preservation.

**Layer 3: Data processing**
Use the Medallion architecture:
- Bronze: Raw source data.
- Silver: Cleaned and standardised data.
- Gold: Business-ready validated datasets.

**Layer 4: Data quality engine**
- Completeness.
- Accuracy.
- Consistency.
- Validity.
- Uniqueness.
- Referential integrity.
- Document integrity.

**Layer 5: Reconciliation engine**
- Source-to-target record matching.
- Customer reconciliation.
- Document reconciliation.
- Relationship reconciliation.
- Exception generation.

**Layer 6: Intelligence engine**
- OCR.
- Document classification.
- Anomaly detection.
- Predictive risk modelling.
- Similarity matching.

**Layer 7: Assurance and reporting**
- Exception management.
- Risk prioritisation.
- Investigation evidence.
- Remediation tracking.
- Power BI dashboards.

# 7. EFFICIENCY AND ACCURACY REQUIREMENTS

This is one of the most important parts of the project.

I want CoreGuard to be highly efficient, reliable, accurate, scalable and explainable.

Adopt these engineering principles:

1. Correctness before intelligence.
2. Deterministic validation wherever possible.
3. No silent processing failures.
4. Complete processing and validation traceability.
5. Explainable exceptions.
6. Reproducible results.
7. Human review for ambiguous or critical cases.
8. Incremental processing rather than unnecessary full reprocessing.
9. Efficient Spark transformations and distributed processing.
10. Configurable validation rules instead of hardcoded business logic.

Implement:
- Automated unit tests.
- Integration tests.
- Data quality tests.
- Model evaluation tests.
- Synthetic defect injection.
- Regression testing.
- Performance and scalability testing.

Set ambitious development objectives, but never claim accuracy figures without measured evidence.

Use labelled synthetic datasets with known defects to establish ground truth.

For critical defect detection, aim for at least 99% recall on a representative, independently labelled test set, subject to measured feasibility.

Do not hide critical exceptions inside an overall data quality score.

# 8. SYNTHETIC DATA GENERATION

The public version must use synthetic data only.

Start with approximately 10,000 synthetic customer records.

Generate realistic customer profiles and supporting documents.

Introduce controlled migration defects, including:

- Missing customer records.
- Duplicate CIFs.
- Incorrect identification numbers.
- Incorrect customer names.
- Missing KYC documents.
- Duplicate documents.
- Incorrect document-to-customer relationships.
- Expired identification documents.
- Corrupted documents.
- Unreadable scans.
- Incorrect document classifications.
- Incorrect legacy-to-target mappings.

Maintain ground-truth labels identifying which defects were deliberately introduced.

The synthetic data generator should be reproducible using fixed random seeds and configurable defect rates.

Do not use real customer information, bank documents or confidential institutional data.

# 9. INITIAL DATA MODEL

Design appropriate schemas and relationships for:

- customer_master.
- kyc_requirements.
- document_inventory.
- document_extraction.
- customer_document_mapping.
- migration_mapping.
- quality_rules.
- quality_exceptions.
- investigation_log.
- migration_quality_score.

Include appropriate primary keys, business keys, timestamps, source identifiers, migration batch identifiers and data lineage fields.

The design must support future expansion into other banking domains.

# 10. FUTURE EXPANSION

Do not limit the architecture to KYC.

CoreGuard should eventually support:

**Phase 2: Customer and account migration**
- Account completeness.
- Account ownership.
- Duplicate accounts.
- Product mapping.
- Account status.
- Customer-account relationships.

**Phase 3: Financial data integrity**
- Opening balance reconciliation.
- General ledger reconciliation.
- Loan balances.
- Deposit balances.
- Transaction history.
- Suspense accounts.

**Phase 4: Intelligent banking data quality**
- Predictive data quality.
- Automated anomaly detection.
- Financial data intelligence.
- AI-assisted investigations.
- Continuous data quality monitoring.

Build the initial KYC module in a way that allows additional modules without redesigning the entire platform.

# 11. GITHUB PROJECT STRUCTURE

Create a professional repository with a modular structure.

Suggested starting structure:

CoreGuard/
- README.md
- docs/
- architecture/
- data/
  - synthetic_customers/
  - synthetic_documents/
  - migration_scenarios/
- ingestion/
- processing/
- validation/
- reconciliation/
- document_ai/
- machine_learning/
- assurance/
- reporting/
- tests/
  - unit/
  - integration/
  - accuracy/
  - performance/
- notebooks/
- configuration/
- requirements.txt

Improve the structure as the architecture develops.

Documentation should explain design decisions, data models, assumptions, algorithms, testing and limitations.

# 12. DEVELOPMENT APPROACH

Work incrementally.

Do not attempt to implement the entire platform in one step.

Start by producing:

1. A comprehensive technical specification.
2. Functional and non-functional requirements.
3. System architecture.
4. Initial entity relationship model.
5. Synthetic dataset design.
6. Migration defect scenarios.
7. First development milestone.

Then implement the project in working, testable increments.

For every development milestone:
- Explain the objective.
- Explain the design.
- Provide complete implementation code.
- Explain dependencies.
- Include test cases.
- Demonstrate expected outputs.
- Document limitations.
- Identify the next milestone.

Do not provide incomplete code snippets when a complete working module is required.

Do not skip testing to accelerate development.

Challenge poor architectural decisions rather than blindly agreeing with them.

# 14. YOUR ROLE AND EXPECTATIONS

Act as a technical partner throughout this project.

Be critical, technically precise and practical.

Prioritise:
- Production-quality engineering principles.
- Accurate financial data handling.
- Scalable architecture.
- Reproducible ML experiments.
- Strong documentation.
- Security and privacy.
- Explainability.
- Measurable outcomes.

Avoid unnecessary complexity, premature AI implementation and technology for technology's sake.

Where multiple approaches exist, compare them and recommend the most appropriate one.

Always distinguish between:
- Deterministic validation.
- Statistical anomaly detection.
- Supervised machine learning.
- Document AI.
- Generative AI.

Do not confuse anomaly scores with confirmed defects or model predictions with proven facts.

---

# FIRST TASK: START COREGUARD

Begin by producing the complete technical blueprint for **CoreGuard v1 — KYC Migration Quality & Assurance Engine**.

The first implementation should use:
- 10,000 synthetic customers.
- Synthetic KYC documents.
- Legacy and target migration datasets.
- Microsoft Fabric and PySpark as the primary data engineering environment.
- Python and Scikit-learn for initial ML development.

Start with the architecture, data model, synthetic dataset design and development roadmap.

Do not jump straight into writing code before establishing the design.

We are building something that should be technically impressive, genuinely useful and credible as a professional Data Engineering, Machine Learning and AI Engineering portfolio project.
