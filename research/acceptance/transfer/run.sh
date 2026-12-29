set -eu
mkdir /tmp/p /tmp/s
tar xf /inpolicy -C /tmp/p
tar xf /instandard -C /tmp/s
git clone -q /in/repo.bundle /tmp/review
cd /tmp/review
test "$(git rev-parse HEAD)" = 5930c3e5baffc48df669e592ea1e0058d84ec00c
git status --porcelain
git rev-parse HEAD HEAD^{tree}
python -V
python -I -B /in/probe.py
python -I -B /tmp/p/tools/sces/validate.py --repo /tmp/review --base 938abbedf786cb1b5b21c2f70b88f6a0c9e17662
python -I -B tools/bootstrap.py
python -B -m unittest discover -s tests -v
python -B -m tools.production ../first
python -B -m tools.production ../second
diff -r ../first ../second
diff -r ../first knowledge
python -I -B /tmp/s/tools/qualification/knowledge.py knowledge knowledge/cases.json --index . --report-sha256 9483471e7e314f09f9633da13e297f2e2576ef664e35ff8be1d513e2f2e57d84
python -I -B examples/offline.py knowledge --sha256 26a01b066f384514927f432d4aad50985203db44237fe4d49f2e347a3eaa993c >/tmp/demo.json
sha256sum /tmp/demo.json sces/releases/v1-0-0/*.json
python -I -B tools/impact.py knowledge c-http9110-12 1
git status --porcelain