# Specification Index 1.0 documentary method

The package answers bounded questions about documents. It cannot establish implementation support, legal applicability, a license, testing or conformance. The source snapshot precedes selection. The signed-off scope of an individual evidence review is the claim and limitations in claims.json. Application rules are local policy. This candidate supplies no publication or current certification receipt.

## Inspect and resolve

Read catalog.json without code. Find a permanent entity ID under entities. Each field has one or more values with scope, conditions, limitations and a binding. Match the binding ID, integer revision and SHA-256 against the canonical single-claim bytes (UTF-8, sorted compact keys and one LF) in claims.json. Follow its dependencies to sources.json by id--revision and inspect the citation locator. Exact private capture hashes are retained. Evidence paths in operation traces reference the same claim keys. All raw input data is inert.

Use resolve with exact issuer and designation. Names include document aliases and registered series. HTTP series part means the numbered position in RFC 7230 section 1. Empty edition, part or publication date leaves it unconstrained. A supplied publication date is an exact ISO string, never rounded. Empty results only describe this inventory. Do not choose a first match, collapse an unresolved row or substitute a successor. Pass the matched ID as the subject of later calls. Verify tests the edition of that specific ID for purpose identity. Other purposes yield unknown.

## Time and change

Days are positive Gregorian ordinals, January 1 of year 1 being day 1. Status returns the latest recorded status event through the supplied day, including same-day terms in sorted order. A publication with no explicit status is labelled Published. Printed expiry is a recorded marker. Corrections and issue dates remain separate in the catalog. Predecessor changes use the dated successor publication and scoped relationship. Partial replacement is distinct from full replacement. RFC 2616 was replaced collectively. A review draft with W3C history keeps its original identity. W3C endorsement has exclusions. Before the first event means the inventory has no earlier action. No continuous validity is inferred.

Effective compares only an explicit effective date. An undated effect stays unknown. A printed month such as the RFC 7158 header is preserved, not converted to the first day. RFC status classifications are documentary metadata, not dates of standards-track promotion. Compare returns selected attributes and last action, with missing fields unresolved.

## Links and supplementary documents

Follow direct replaces, partially-replaces, updates, targets and incorporates in their stated direction. Partition facts qualify the HTTP split. Successors reverses full and partial replacements. Reports reverses targets. An update can record a retirement note and does not by itself supersede a document. Use the underlying facts for edge scope. Recurse on distinct IDs for earlier ancestors. An empty list does not disprove other relationships.

Assemble appends current verified reports and XML errata registers to the resolved base for inspection. Registers contain proposals, not necessarily approved changes. Incorporated material is already represented in the edition. Use reports to inspect rejected, held or pending items and their targets. Verified-on filters exact targets by the latest dated disposition through a chosen day. Same-day reporting and verification count as verification. Conflicting terminal outcomes remain unresolved. Undated registers do not yield dated verification. The day is an event cutoff within this package. To reconstruct what a consumer knew, pin the earlier package digest separately.

The rich inventory and coverage report disclose the search frame, exclusions and unobserved dimensions. No independent approval can be inferred from a local digest. Missing mappings, changed evidence, unresolved contradiction, withdrawal or expiry require a new review before current reliance.

## Citation and report boundaries

Rules 1.0.1 use projection schema 1.1.0 over the unchanged SI-1 source schema.
Available lists the optional fields supplied by selected facts. First test every
known constraint. Any contradiction excludes the identity regardless of other
gaps. Only compatible rows can be unresolved for missing requested fields.
Inspect matched and unresolved lists separately. Accept one match only when no
unresolved alternative remains. Unqualified describes the absence of live approval.

Only exact IDs in the selected targets relation support a report query. This
covers RFC 4627, 7159 and 8259 and XML 1.0 editions 1 through 5. Labels require
prior resolution. Blank, missing or out-of-scope IDs and invalid ordinals
leave every row unresolved. Never count such results. A valid target can have
zero verified reports on a date. Undated XML registers remain unresolved and
cannot establish absence. Reports here are RFC errata and XML registers only.
No independent amendment, addendum, corrigendum or complete survey of other
instruments is implied. Current assembly must never backdate a later correction.
