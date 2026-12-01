# Research Protocol and Evidence Appraisal

## 1. Question specification

Before searching, record:
- the exact research question or claim;
- population/context;
- exposure/intervention and comparator where applicable;
- outcomes;
- eligible study designs;
- date and language limits;
- databases/services searched;
- inclusion and exclusion criteria.

Do not silently narrow or broaden the question after seeing results.

## 2. Search and provenance

For each search, preserve:
- exact query string and filters;
- service/database and date/time;
- tool name and schema version or captured schema;
- returned candidate identifiers;
- pagination and result limits;
- failures, retries, and inaccessible sources.

A single Scite search is not automatically a comprehensive systematic search across all relevant databases.

## 3. Reference verification (Sentinel)

- Resolve identifiers against returned records.
- Compare DOI, title, author list, year, journal, and publication type.
- Inspect editorial notices when explicitly present.
- Distinguish retraction, correction, and expression of concern.
- If no record is returned, report "not located in the searched response/index" rather than "fabricated".
- Distinguish metadata confirmation from full-text retrieval and appraisal.

## 4. Evidence mapping (Synthesizer)

Classify citation contexts as:
- supporting;
- contrasting;
- mentioning;
- mixed;
- unknown / insufficient context.

These are descriptions of how citing works characterize a cited work. They are not direct effect estimates and do not by themselves establish truth, causality, consensus, or study quality.

For each included study, assess:
- design and risk of bias;
- sample/population and setting;
- exposure/intervention and comparator;
- outcome definition and measurement;
- effect size and uncertainty, if reported;
- confounding, missing data, and limitations;
- funding/conflicts and publication status;
- applicability and external validity.

Do not synthesize abstracts as though they were full texts.

## 5. Screening and audit (Auditor)

Every candidate should have a decision:
- included;
- excluded;
- pending.

Each exclusion requires a reason and screening stage. Use two independent reviewers and adjudication for high-stakes systematic reviews where feasible. Record deduplication separately from eligibility exclusions.

## 6. PRISMA boundary

Do not label a report PRISMA-compliant unless the search strategy, information sources, date searched, deduplication, screening stages, full-text eligibility, exclusion reasons, and flow counts are actually documented. The audit log in this project is a technical event log, not by itself a PRISMA report.

## 7. Reporting language

Prefer:
- "The returned citation context was classified as supporting..."
- "The metadata record indicates..."
- "The full text was not accessed in this workflow..."
- "No matching record was returned by this query..."

Avoid:
- "Proven" based only on citation tallies;
- "fake DOI" based only on no search result;
- "not retracted" when editorial status was absent;
- "read in full" when only metadata or abstract was inspected.
