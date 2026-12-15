# Domain and evidence contract — draft

Entities: SourceDocument, SourceVersion, Provision, Amendment, ApplicabilityCondition, Exception, RuleVersion, Fact, EvidenceRef, ProofRef, TestCase, ReviewDecision, Finding. A normative rule is not a document chunk. Distinguish legal provisions, accounting standards, technical schemas and guidance; do not silently resolve conflicts.

SourceVersion fields: canonical ID, authority, URI, retrieval timestamp, byte hash, media type, document version, publication and effective dates, amendment relations, rights, exact locator, extraction provenance. RuleVersion fields: ID, semantic version, domain, statement, formal predicate, source refs, conditions, exceptions, required facts, temporal interval, numeric/rounding policy, proof/test refs, independent reviews, approval state. Finding: input IDs, rule version, as-of date, verdict, checked conditions, missing facts, calculation trace, citations, limitations. A rule with incomplete normative evidence is not certified. Technical/invariant rules may have a formal definition rather than legal citation; label them accordingly.

## B-TECH
See TECHNICAL_ONTOLOGY.md/.json for a draft limited to the frozen generic UBL and synthetic pilot. No normative scope expansion.
