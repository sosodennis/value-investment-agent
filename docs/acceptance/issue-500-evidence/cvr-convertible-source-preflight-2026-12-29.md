# CVR convertible source preflight

Status: **NO-GO for issuer-wide share-claims admission**. This bounded review
checks the retained Q2 and Q3 filings and the official SEC submissions index
for a filed CRM Funding loan agreement or a same-date all-holder inventory.
It does not reopen general candidate search.

## Retained filing evidence

| Accession | Source | Raw SHA-256 | Filing evidence |
| --- | --- | --- | --- |
| `0000019871-26-000022` | `cvr-20260630.htm`, Q2 10-Q, 2026-06-30 | `39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7` | Note 12 describes the July 31, 2026 CRM Funding term loan, principal USD 1.5m, interest 1.25% plus prime with 7% floor, maturity July 31, 2027, monthly interest, no-prepayment-penalty, all-assets lien, and working-capital/general-corporate use. |
| `0000019871-26-000025` | `cvr-20260930.htm`, Q3 10-Q, 2026-09-30 | `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce` | Notes 10 and 12 report USD 1.5m outstanding at September 30, 2026 and repeat the loan terms. |

The retained filing indexes list the 10-Q primary, XBRL and certification
exhibits. Neither includes the executed loan and security agreement. The
filing summaries describe a debt instrument and do not disclose a conversion
right, warrant, or equity settlement term. This supports the specific debt
observation already admitted by the current-debt owner. It does not establish
complete instrument terms or issuer-wide absence of other share claims.

The deterministic visible-text search on the two retained 10-Q primaries
found zero matches for `convert\w*`, `debenture\w*`, and
`exchangeable\w*`. The three `warrant\w*` hits in each filing concern
product warranties. The three `option\w*` hits concern a lease renewal
option. These text-search results are a locator aid, not an all-holder
absence witness.

## SEC filing-index check

The official submissions response for CIK `0000019871` was retained byte for
byte in [`cvr-sec-submissions-2026-12-29.json.gz`](cvr-sec-submissions-2026-12-29.json.gz).
The decompressed response body SHA-256 is
`b8a0400ba113c2cd3c1bddd0b8ff212eb61eb20f15f3907c6f8b8838ea817cf4`; the
gzip artifact SHA-256 is
`4e8957fe7333d17a667675c7c110f41f991b34d842ac83b8f5cbbb9b791e2837`. The
SEC API response returned HTTP 200 and 63,615 bytes. Filtering its recent
filings from 2026-07-01 through 2026-08-15 returned one filing:

| Filing date | Form | Accession | Primary document |
| --- | --- | --- | --- |
| 2026-08-06 | 10-Q | `0000019871-26-000022` | `cvr-20260630.htm` |

No 8-K or separately indexed loan agreement appears in that interval. This
does not prove that no private agreement exists. The executed agreement is
not present in the retained public artifact set reviewed here.

The same retained response also covers the frozen cutoff window after the
Q3 measurement date. From 2026-09-30 through the 2026-12-26 cutoff, it lists
only the 2026-11-06 Q3 10-Q (accession `0000019871-26-000025`) and the
2026-11-20 8-K (accession `0000019871-26-000028`). The retained 8-K source
screen found only the CEO departure disclosure and no equity-claim terms.
This closes the public filing-index screen through cutoff, but filing
silence does not establish private loan terms or an all-holder absence
witness.

## Reproduction

Working directory:
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
python - <<'PY'
from pathlib import Path
from urllib.request import Request, urlopen
from gzip import GzipFile

url = 'https://data.sec.gov/submissions/CIK0000019871.json'
request = Request(url, headers={
    'User-Agent': 'value-investment-agent issue-500 evidence research contact research@example.com',
    'Accept-Encoding': 'identity',
})
with urlopen(request, timeout=30) as response:
    assert response.status == 200
    body = response.read()
with Path('docs/acceptance/issue-500-evidence/cvr-sec-submissions-2026-12-29.json.gz').open('wb') as raw_output:
    with GzipFile(filename='', fileobj=raw_output, mode='wb', mtime=0) as output:
        output.write(body)
PY
gzip -dc docs/acceptance/issue-500-evidence/cvr-sec-submissions-2026-12-29.json.gz | shasum -a 256
python - <<'PY'
from pathlib import Path
from html import unescape
import re

root = Path('/Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220')
for name in ('0000019871-26-000022-cvr-20260630.htm', '0000019871-26-000025-cvr-20260930.htm'):
    text = unescape(re.sub(r'<[^>]*>', ' ', (root / name).read_text(errors='ignore')))
    text = re.sub(r'\s+', ' ', text)
    print(name)
    for pattern in (r'convert\w*', r'debenture\w*', r'exchangeable\w*', r'warrant\w*', r'option\w*'):
        print(pattern, len(re.findall(pattern, text, re.I)))
PY
python - <<'PY'
import json
import gzip
path = 'docs/acceptance/issue-500-evidence/cvr-sec-submissions-2026-12-29.json.gz'
recent = json.loads(gzip.open(path, 'rb').read())['filings']['recent']
for i, form in enumerate(recent['form']):
    date = recent['filingDate'][i]
    if '2026-07-01' <= date <= '2026-08-15':
        print(date, form, recent['accessionNumber'][i], recent['primaryDocument'][i])
PY
python - <<'PY'
import gzip
import json

path = 'docs/acceptance/issue-500-evidence/cvr-sec-submissions-2026-12-29.json.gz'
recent = json.loads(gzip.open(path, 'rb').read())['filings']['recent']
for i, form in enumerate(recent['form']):
    date = recent['filingDate'][i]
    if '2026-09-30' <= date <= '2026-12-26':
        print(date, form, recent['accessionNumber'][i], recent['primaryDocument'][i])
PY
```

The source-hash and original-text commands exited 0. The filing-index replay
returned exactly the two rows listed above. The exact raw source hashes are
listed above and match the retained source receipts.

## Candidate and owner disposition

The first unresolved share-claims owner role remains
`convertible_instruments`. There is a source-bound USD 1.5m debt fact at
2026-09-30, but no executed agreement, complete same-instant issuer-wide
inventory, or registered all-holder absence witness. Keep the role missing
for diluted-share admission and stop before full release or calculation.

The existing bounded candidate matrix remains NO-GO for all eight candidates.
The more recent retained RCMT preflight also remains NO-GO: its annual parser
gate refuses the three periods, the retained Q3 share and award observations
are not admitted and do not share the frozen CVR tuple, and its capital and
quote-policy gates are missing. No alternative candidate currently passes
the source-only preflight for FCFF, same-date share claims, capital roles,
and an eligible quote path.

One next owner action is for the CVR share-claims owner to obtain and admit the
executed loan agreement if available, then prove the complete cutoff-bound
issuer-wide award, convertible, warrant, right, and other-share-class scope.
If the agreement is unavailable, proceed only if another retained source
provides an explicit complete all-holder witness. Stop this CVR attempt if
neither artifact changes the public owner disposition. #500 remains OPEN and
PR #684 remains Draft / `Refs #500`.
