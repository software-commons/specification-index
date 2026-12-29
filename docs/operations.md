# Operation review brief SI-1

Scope covers specification-index 1.0.0, projection schema 1.1.0 and rules 1.0.1, reader 1.1.1.
Source commit 7a697e37f293e25e64be7b520ac27afe9692add5. Use the SCES and SCIRS pins in AGENTS.md.
See method.md for input conventions and exclusions. The offline catalog retains all
scope dimensions. Rules and explanations are local method, identified as policy.
Record labels and conditions come from exact claims. The production case oracles
use explicit publisher observations and enumerated IDs. No engine outputs
serve as expected values. Interpret conflict cases as adverse hypotheses about
the named documents. They need not yield a conflicting evidence disposition.

| Operation | Primary question | Adverse interpretation tested |
| --- | --- | --- |
| resolve | Is the issuer and edition combination exact? | STD 90 does not identify RFC 7159 even though it is an earlier JSON edition. |
| status | Which recorded action was last at this day? | RFC 7158 header date cannot override the registration event. |
| effective | Does a dated notice establish effectiveness by this day? | RFC publication is insufficient. A W3C announcement supplies explicit evidence. |
| verify | Does the requested edition equal the supplied record's edition? | A predecessor number on a successor ID fails. |
| compare | Which selected attributes differ? | RFC 7158 and 7159 have the same publisher month but distinct registered days. |
| assemble | Which additional identities warrant inspection? | Rejected EID 8437 and held EID 4388 do not count as verified. |
| verified-on | Which target reports were verified by the day? | EID 8437 remains a report after rejection. EID 4336 has two events on its verification day. |
| replaces | Is full replacement documented? | RFC 7158 header versus the maintained series index. |
| updates | Is a direct update recorded? | Conditional draft wording changes no published RFC. |
| successors | Which inverse change edges exist? | Current RFC 4627 lineage does not add the disputed RFC 7158 edge. |
| targets | Does a supplement name its base? | Rejection does not retarget EID 8437. |
| reports | Does the inverse include non-accepted reports? | Do not filter by acceptance at this step. |
| incorporates | Did an edition incorporate earlier changes? | A statement of intent in RFC 8259 is insufficient. |
| partially-replaces | Does the named RFC replace a limited portion? | RFC 9111 replaces the cache specification, not part of RFC 7230. |

The initial preflight review is preserved in research/preflight. Its recommendation to revise was accepted.
Amendment 3 added 15 identities and explicit date and partition controls. The final suite also
tests on-day report verification, unknown histories, invalid types and dates, unresolved
part filters, stale pins, ordering and a simulated later reversal. No technical clause,
legal conclusion or preference ranking is supported. No external dataset or adapter is required.
Evidence recheck is due 2027-03-29T00:00:00Z or earlier on change. This is not a grant of current trust.
