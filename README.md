# Specification Index

A citation can stay fixed even when a publisher retires, corrects or replaces the document.
Specification Index preserves the identity, evidence and dated actions for each selected record.

**Unpublished 1.0.0 candidate.** The [offline package](knowledge/) contains 74 identities,
875 selected claims, 878 dependency bindings and 14 declarative operations. It covers
JSON RFCs, XML 1.0, HTML publication history and targeted W3C Process and HTTP changes.
The [coverage register](registry/coverage/current.json) records limits. The SCES
selection is a candidate input, not a public release or certification.

[Citation review](docs/citation-review.md) covers rules 1.0.1 and projection schema 1.1.0.
The 1.0.0 evidence selection remains unchanged. Use the new manifest digest.
For dated reports use examples.offline.verified_on with an exact target ID and
an ISO date. Invalid references raise ValueError. In inspect, null verified_then
means outside the report inventory. Check report_status before interpreting an
empty list. An unresolved XML register cannot establish absence.

## Try an exact citation

With Commons Engine 1.1.1 installed, use these offline commands from this directory.

For a single citation, choose a day and supply this exact knowledge document digest.
The summary retains your request even when the citation is ambiguous.

```sh
python -B -m examples.lookup knowledge --sha256 afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497 --issuer RFC-Editor --designation RFC --edition 8259 --as-of 2026-05-27
```

Change `--as-of` to `2026-05-28` to compare the two days. `verified_count`
changes from zero to five in this inventory. `current_inspection_set` stays
the same. A null count means reports are outside scope or unresolved.
Check `report_scope`, `report_status` and `undated_or_disputed` for the reason.
An unknown effective date also stays null.

Omit `--edition` to leave it open. Optional `--part` and `--published`
constrain the citation. Both date arguments use YYYY-MM-DD. Check `matched`
and `unresolved` separately. Only one match without unresolved alternatives
gets a dated result. Add `--full` for the original `inspect` response with
the resolution trace and, for a unique result, evidence citations.

### XML 1.0 edition 1

Use `--issuer W3C --designation "XML 1.0" --edition 1 --as-of 2000-10-06`
with the same package and digest. **Leave current standing open.** The
summary adds `status_note` even when you resolve this edition by publication
date. The same caution applies to the unchanged `--full` response.

`Recommendation` records the action on 1998-02-10 (`c-xmlone-9`, revision 1).
In this selection, `successors` for edition 1 and `replaces` for edition 2
both return empty lists. Neither rules out a replacement. The `incorporates`
link from edition 2 points to the first errata register (`c-xmltwo-10`,
revision 1). Keep that link separate from edition succession. Check the
issuer's records before relying on this history. For a future selection,
[review any new lineage evidence](docs/replay.md#correction-drill) and
recheck both directions, dated status and `compare` together.

### Check which reports were excluded

Add `--report-evidence` to the single-citation command above. The summary
gains a `report_evidence` field. For RFC 8259, compare the same 14 reports on
both days. Look at errata 5210 and 5853. Both appear in the excluded group
on May 27. On May 28 the former matches the filter and the latter remains
excluded. Follow their status citations to distinguish verification from
rejection. The [report view](examples/report_evidence.py) includes only
reports targeting the resolved identity. It omits unrelated catalog rows
that the filter also excludes.

Each report has a target binding, label, filter group and recorded actions.
Use only actions marked `through_cutoff` for the chosen day. Later actions
supply context. Actions on the same day have no implied order. The reader
determines the group. Do not infer it from the last line of the history.
An undated XML register has an empty action list and remains unresolved.
A null report view means the citation lacks a unique target in the report
inventory. A conflicting or unresolved filter supplies no count.

Read `assembly_status` separately from `report_status`. The summary
withholds the current set when assembly is unresolved or conflicting.
If the reader cannot supply a resolution, report filter or assembly
value at all, the command stops with a diagnostic.

This is an unqualified reading aid for the pinned package. Keep `--full`
separate to reproduce the original response. Neither view establishes
current authority, continuing effect or complete publisher coverage.

For the raw reader operations and the five-role example, run

```sh
python -m commons_engine knowledge
python -m commons_engine knowledge resolve --input '{"issuer":"RFC-Editor","designation":"RFC","part":"","edition":"7159","published":""}'
python -m commons_engine knowledge successors --input '{"id":"RFC 7230"}'
python -I -B examples/offline.py knowledge --sha256 afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497
```

The last command exercises five illustrative downstream roles without importing publisher code.
The output separates historical verification and current inspection material. Read
[method](docs/method.md), [case rationale](docs/operations.md), [reproduction and correction](docs/replay.md)
and [research reconciliation](research/reconciliation.md). Inspect [catalog.json](knowledge/catalog.json)
directly without running software. Individual evidence revisions live in sces/records.
There is no assertion of conformance, certification or current deployment support.


## Purpose

Identify an authoritative document independently of what it describes. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown.

## Information coverage

The intended inventory includes: Standards, specifications, editions, amendments, corrigenda, issuing authorities, normative status, effective dates, succession and document lineage. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes issuer catalogs, dated documents, errata and withdrawal notices, respecting redistribution limits.

## Examples

These are illustrative modeling examples, not qualified research findings:

- A standard edition and its amendment are separately identifiable, with their publication and effective dates.
- A withdrawn predecessor remains resolvable; a newer edition is not silently substituted for an older citation.

## Scope limits

Identify the document edition without inferring a new version of the subject or interpreting its rules.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## Evidence and methodology

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. This charter does not claim those controls have already been implemented or passed.


## Run the offline fixture

Use Python 3.12 and separate clean checkouts of software-commons/.github at
`2db0a594e7dbc50c62659c9e306e9c2e3c48a0da` (standard) and
software-commons/commons-engine at `a86b40ced8a6c064b47033a14bcfcbd16f16a35f` (reader).
These are the initial interpretation pins. Archive both for replay. The evidence
validator uses a separate .github checkout at the SCES baseline in AGENTS.md (policy).
From a fresh virtual environment with those three directories beside this checkout, run

```sh
python -m pip install -r ../standard/tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-build-isolation --no-deps ../reader
python -I -B ../policy/tools/sces/validate.py --repo .
python -I -B tools/bootstrap.py
python -B -m unittest discover -s tests -v
python -B tools/fixture.py ../demo
python -I -B ../standard/tools/qualification/knowledge.py ../demo ../demo/cases.json --fixture
python -I -B examples/consumer.py ../demo
python -m commons_engine ../demo
```

The generated knowledge.json binds records.json, schema.json and cases.json.
The input fingerprint is a truncated synthetic SHA-256, never a release commit.
The five illustrative consumer roles share a local reader and return traces
without claiming external identifiers or compliance.

| Question | Operation and limits |
| --- | --- |
| Exact citation | resolve filters issuer, designation, part, edition and literal publication date. Empty edition or date leaves that field open. Preserve all matches and unresolved rows. |
| Status | status accepts a Gregorian ordinal day from date.toordinal(). The fixture treats absent withdrawal as no recorded withdrawal within its closed history. Missing effectiveness stays unknown. |
| Lineage | updates, replaces and partially-replaces traverse direct outgoing edges. No transitive equivalence is implied. |
| Edition contents | assemble returns the supplement IDs to append to the base in the fixture snapshot. It omits incorporated items and does not reconstruct text. |
| Reference verification | compare reports field equality and unknowns. No ranking, product recommendations, certification or clause-level decisions are supported. |

## Registry and governance

Synthetic inputs live only in tests/fixtures/entities and use schemas/domain/fixture.json.
Allocate opaque 32-character lowercase hexadecimal IDs and shard by the first
two characters. One file per ID keeps unrelated bytes unchanged. Preserve old
names as aliases, retain retired records and assign distinct IDs for splits,
merges and new editions. Record outgoing relations and derive reverse views.
Add a fixture by copying the schema fields into its own shard and updating
the explicit expected cases for the new population. The disputed flag is
only a synthetic conflict control.

Production admission requires a candidate and disposition in registry/candidates,
permanent identity and kind in registry/entities/<shard>/<id>.json, exact
eligible claim revisions for labels, attributes and links, rights and inspection
boundaries, and dated registry/coverage/current.json and snapshots. Keep
evidence under sces and domain schemas under schemas/domain. The fixture schema
cannot establish production eligibility.

The main ruleset requires a PR, resolved threads and strict GitHub
Actions checks for Evidence / SCES validation, Specification validation and qualification / Knowledge conformance.
The owner authorized zero GitHub approvals and no last-push approval. Force pushes and deletion are blocked with no bypass actors. Independent Codex technical and scientific reviews remain mandatory. The report-bound interpretation workflow also checks the production candidate. No check authorizes publication.

### Documentary claim bindings

The structural entity schema is schemas/domain/entity.json. After separate
SCES validation, call `tools.registry.project(root, selection)` with a frozen
index root (Path) and the exact claim key list from the checked selection.
The returned entities and derived incoming edges are JSON data. This internal
projection cannot select claims, authenticate review or approve publication.

Each binding names a field, claim ID, integer revision and SHA-256 of the
original record bytes at sces/records/claim/<id>--<revision>.json. Use
`spec-<opaque-id>` for the SCES subject and the field name in scope.field.
Use stable issuer and edition tokens in both the identity values and
applicable scopes. Record prose separately from those tokens. Edge values
and their target scope must agree. The positive projection requires kind,
label, designation, issuer, edition, locator, rights and inspection boundary.
It preserves conditions and limitations. Omitted fields carry no assertion
of absence. Conflicts and non-affirmative findings stay in the evidence
registry for separate treatment. See tests/test_registry.py for temporary
test doubles exercising the field checks without claiming SCES validation.

See the [independent review](docs/review.md) and [candidate terms](TERMS.md).

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Specification Index contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
