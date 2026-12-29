# Offline reproduction and correction

From a clean candidate checkout use Python 3.12 and a separate environment. Export these
revisions to sibling directories without changing their upstream checkouts.

| Directory | Repository | Commit |
| --- | --- | --- |
| policy | software-commons/.github | ab26f278422772f2d9e5d4dd016407d14372a710 |
| standard | software-commons/.github | 2db0a594e7dbc50c62659c9e306e9c2e3c48a0da |
| reader | software-commons/commons-engine | a86b40ced8a6c064b47033a14bcfcbd16f16a35f |

The first reader baseline is Commons Engine 1.1.1 for contract 1.0. No previous release exists.
Pin all three independently. Use an authorized local wheelhouse to install without network.
Retain full Git history for SCES verification. The base below predates the first selected input.

```sh
python -m pip install --no-index --find-links ../wheels -r ../policy/tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-deps --no-build-isolation ../reader
python -I -B ../policy/tools/sces/validate.py --repo . --base 938abbedf786cb1b5b21c2f70b88f6a0c9e17662
python -I -B tools/bootstrap.py
python -B -m unittest discover -s tests -v
python -B -m tools.production ../first
python -B -m tools.production ../second
diff -r ../first ../second
diff -r ../first knowledge
python -I -B ../standard/tools/qualification/knowledge.py knowledge knowledge/cases.json --index . --report-sha256 9483471e7e314f09f9633da13e297f2e2576ef664e35ff8be1d513e2f2e57d84
python -I -B examples/offline.py knowledge --sha256 26a01b066f384514927f432d4aad50985203db44237fe4d49f2e347a3eaa993c
```

The pinned SCES builder can regenerate missing candidate artifacts using --write-build in an
isolated checkout. Keep the exact selection, policy and source commit unchanged for reproduction.
The report hash is the raw digest, not the approval of an authority.

## Correction drill

Run `python -B -m tools.drill ../standard/tools/qualification/knowledge.py` to exercise the advisory gate and expired mock trust on temporary copies.

Use tools/impact.py with a selected claim ID. It identifies dependent identities, links,
case and rule scope, and bound files conservatively. An edition change can alter even an
unmatched filter result. Revoke current trust for the entire affected digest externally.
Keep the prior selection, artifacts and receipts. Append a dated SCES advisory naming
the old qualification report, its raw digest, the exact affected claims and the reason.
Withdraw the active selection under the pinned policy and remove the distribution from
the current approved list. Keep verification of historical bytes separate from any current
eligibility. No candidate here has a current approval to restore.

Append corrected immutable revisions with fresh receipts and conflict decisions. Freeze the
new input commit, select it in a new release with previous_report pointing to the preserved
report and digest, then rerun review, rebuild, CI and independent replay. Renew any
authorization separately. Do not reuse a decision across changed inputs, evidence expiry,
readers, policies, rules, dependencies or attachments. Use an independently trusted ledger
for current receipt status. A checksum, past replay time or restored file cannot supply it.
