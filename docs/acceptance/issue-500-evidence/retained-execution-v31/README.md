# V31 retained annual mapping qualification

V31 replays the retained annual mapping and publication set after the issuer-wide award coverage owner was tightened. It preserves V30 and adds no filing, mapping, release, publication, or valuation authority.

## Frozen identities

- Worktree `/Users/denniswong/.codex/worktrees/issue-500-positive-cvr/value-investment-agent`
- Branch `codex/issue-500-positive-cvr`
- Candidate HEAD `1cd21b1036d5d372aef42297337073659ec05792`. The source changes were uncommitted.
- Predecessor `issue500-original31b-execution-v30`, resource SHA-256 `dbac3f52829fb8fb7dbed6ce55aafd8bb6d37a1ca4b1710c47aebd6730b0b3bf`
- Executing closure 74 files, digest `683fe1183e13bd12daff9a80b60958a4a6eb82f1892ec7dca52268682dee98d5`
- V31 resource `issue500-original31b-execution-v31`, SHA-256 `78459a6486505404185929e848463a83e1497cb80eab0a16802e3979d4ba8b1d`
- Changed V30 executing source was `equity_coverage.py` from `95f7c16fe7d3046bc33dee759ccd9cf02016fbf9e2ee67ef0bf6dbb31e984e88` to `1f3e53224b968e10bebb49dac27425841e37350cd5f60ca3608acee3d731d2fb`.
- Candidate code-identity artifact SHA-256 `a1b288f8e09f34bdde45c2ba8b80f393cd5319daafb7526f49291987dbd7b7b4`
- Installed-loader code-identity artifact SHA-256 `7abdb5d6fc1608ff8242f93acc40c746d48a3332f7bc4dc91ab2ab82f11423ad`
- Retained replay input manifest SHA-256 `45560bea1e06d809defecb87936ba1bdafe2b791bb9ce47d3c2518eb1fe03514`
- Private replay locator SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`
- Candidate mapping replay output SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`
- Candidate historical replay output SHA-256 `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`
- Installed-loader historical replay output SHA-256 `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`

## CVR source and role evidence

Both parser results use parser version `2.47.4` and validation profile
`6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018`. The
retained source availability dates precede cutoff `2026-12-21T14:15:50.918044Z`.
The later capture timestamps remain separate from source availability.

| Filing | Primary and source SHA-256 | Parser input and fact digest | Report hash and parser artifacts | Available and captured |
| --- | --- | --- | --- | --- |
| Q2 accession `0000019871-26-000022` | `cvr-20260630.htm`, `39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7` | `0c71ed6e3b3c056783aac9d4d584882b2f70c244156f2a8c12e167359ebe7af3`, `a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe` | `e9a3d1786ab4821d951e922cfeb7a9ddd8b8d299d5d2783b0b12e0c39aa4359a`; delivery `sec-parser-action-delivery-v2:e1a2ce07e89c76e762b5d549b8e05f090f844751e074fe9cf672a74e49a918db`; result `sec-parser-action-result-v2:917964d2b44b14221c13ef0fbf505d612c1aa769f755f3378f25ef1ff56bb09f:9c61c914f9e12be8c4bce20f7449099113aad96d65fbb19b71aa750c3f789bf6`; use `sec-parser-action-use-v2:c9d843415d2043adbcd84dfb2bdacf51c9a97a13ed91ecf25d4ac4e54e600d48` | available `2026-08-06T21:07:25Z`, captured `2026-12-21T16:53:19.424138Z` |
| Q3 accession `0000019871-26-000025` | `cvr-20260930.htm`, `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce` | `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`, `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b` | `780112571aa7372083dc1dfcb93648c0c5788992007f9bbe59d81d2a2e1c930a`; delivery `sec-parser-action-delivery-v2:dcaa59f859f7c45d3ce4d74cb117188d419e912a64ceb24a6df1025521f33f9b`; result `sec-parser-action-result-v2:5b727ae7f1371ad85a5aecba49cbbe60288115d7b1cce5507d37a2342f5e6dbd:875774c5a1d4d0fb625a53ad04e9dd39ef53a1497aeec508db93a7c34d5bd1df`; use `sec-parser-action-use-v2:118c01238d798c421aff612daa7bde60486bddaa983b7561305aafa6e2c5cbf6` | available `2026-11-06T16:31:34Z`, captured `2026-12-21T15:34:56.157301Z` |

The owner selector selects one Q3 `OtherLiabilitiesCurrent` fact for
2026-09-30, USD 1,500,000, decimals `-3`, context
`C_4b135620-fb04-4b6e-9306-6dcd7cbea6b7`. The typed accounting rule has one
positive component. Dimensioned carrying amounts and the dimensioned
`LinesOfCreditCurrent` fact serve as corroboration. The July 31 face amount and
the dimensionless zero `LinesOfCreditCurrent` fact are exclusions. The exact
Note 10 and Note 12 passages stay attached to their parser fact digests. The
stale fair-value passage that calls the current note "June 2026" stays marked
excluded.

Q2 evidence records the March facility at 2026-06-30 and its payoff on
2026-07-31. The owner rule records Q2 parser artifacts and exact fact digests
inside prior-instrument evidence. It adds no Q2 fact to the Q3 debt component.

The fixture `fundamental-service/tests/fixtures/issue500-cvr-current-debt-source-evidence.json`
has SHA-256 `52aff68f3e565f679456f47efbbfc492cdbfccd2b590a921baa24d2efceba16d`
and contains the exact Q2 and Q3 source-bound facts used by the owner tests.
An exit-0 digest-membership check from `fundamental-service/` matched all five
Q2 fixture facts and all nine Q3 fixture facts to the retained parser-report
JSON copies at `/tmp/issue500-v38-cvr-q2-parser-report.json` and
`/tmp/issue500-v38-cvr-q3-parser-report.json`. The copies' SHA-256 values match
the report hashes above. The complete parser reports remain identified in the
V37 and V38 receipts.

## Replay results

The candidate and installed loader each reproduced 500 retained mapping
decisions, with 490 approved and 10 abstained. Their mapping output bytes match.
Both historical replays reproduced four publications and 20 classifications.
The V31 verifier reports `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

This qualification tests the retained annual mapping closure. A separate typed
quarterly mapping helper and owner tests now consume the retained Q2/Q3 parser
identities and invoke the existing CVR selector, but no Service/API caller
imports that helper or persists its decision. It is not an
`AutomaticMappingDecisionV1` admitted by valuation ingestion, and V31 does not
qualify this new quarterly helper because it is outside the retained annual
execution closure. The next product judgment is a formal, owner-bound way to
persist and consume this one quarterly mapping decision while preserving the
existing ingestion mapping gate. Full capital and FCFF eligibility, release,
valuation calculation, waterfall, diluted shares, per-share value, and Decimal
oracle remain untested.

## Commands and exits

All replay commands ran from the CVR worktree root. The qualification root was
`docs/acceptance/issue-500-evidence/retained-execution-v31`.

Candidate mapping replay returned exit 0 with 500 decisions, 490 approved,
and 10 abstained.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v31 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/replay-scripts/candidate-replay.py
```

Candidate historical replay returned exit 0 with four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v31 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/replay-scripts/candidate-historical.py
```

The V31 resource builder returned exit 0 and emitted resource SHA-256
`78459a6486505404185929e848463a83e1497cb80eab0a16802e3979d4ba8b1d`.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/build-candidate-resource.py
```

The installed-loader mapping replay returned exit 0 with the same 500 decisions
and status counts.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v31 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/replay-scripts/candidate-replay.py --official
```

Installed-loader historical replay returned exit 0 with four publications and
20 classifications.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v31 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/replay-scripts/candidate-historical.py --official
```

The V31 integrity verifier returned exit 0.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v31/tools/verify-v31.py
```

From `fundamental-service/`, the fixture-to-report digest membership check
returned exit 0 with five Q2 facts and nine Q3 facts matched.

```sh
uv run --frozen python - <<'PY'
import hashlib, json
from pathlib import Path
from fundamental_service.arelle_parser import ParsedXbrlFactV1
from fundamental_service.serialization import sha256_digest
fixture = json.loads(Path('tests/fixtures/issue500-cvr-current-debt-source-evidence.json').read_bytes())
for label, report_path in [('Q2', '/tmp/issue500-v38-cvr-q2-parser-report.json'), ('Q3', '/tmp/issue500-v38-cvr-q3-parser-report.json')]:
    raw = Path(report_path).read_bytes()
    report = json.loads(raw)
    report_facts = {sha256_digest(ParsedXbrlFactV1.model_validate(fact)) for fact in report['facts']}
    selected = [ParsedXbrlFactV1.model_validate(fact) for fact in fixture['sources'][label]['facts']]
    selected_digests = {sha256_digest(fact) for fact in selected}
    assert selected_digests <= report_facts
    assert report['source_content_hash'] == fixture['sources'][label]['parser_input_hash']
    print(label, hashlib.sha256(raw).hexdigest(), len(selected_digests), len(report_facts))
PY
```

From `fundamental-service/`, the focused owner and retained-loader suite passed
323 tests and skipped 16.

```sh
uv run --frozen pytest tests/test_cvr_current_debt_mapping.py tests/test_current_debt_mapping.py tests/test_accounting_roles.py tests/test_automatic_mapping.py tests/test_automatic_mapping_security.py tests/test_retained_annual_mapping.py tests/test_api.py -q --tb=short
```

Ruff check and format check returned exit 0. Ruff `0.14.10` ran from the local
uv cache.

```sh
uvx --offline --from ruff==0.14.10 ruff check fundamental-service/src/fundamental_service/accounting_roles.py fundamental-service/src/fundamental_service/current_debt_mapping.py fundamental-service/src/fundamental_service/retained_annual_mapping.py fundamental-service/tests/test_cvr_current_debt_mapping.py fundamental-service/tests/test_retained_annual_mapping.py
uvx --offline --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/accounting_roles.py fundamental-service/src/fundamental_service/current_debt_mapping.py fundamental-service/src/fundamental_service/retained_annual_mapping.py fundamental-service/tests/test_cvr_current_debt_mapping.py fundamental-service/tests/test_retained_annual_mapping.py
```

`python3 scripts/architecture_guard.py` and `git diff --check` ran from the
worktree root and returned exit 0. From `fundamental-service/`,
`python -m compileall -q src/fundamental_service tests/test_cvr_current_debt_mapping.py tests/test_retained_annual_mapping.py` returned exit 0.

No source acquisition, Compose, Service, automatic mapping approval, release,
calculation, workspace waterfall, or Decimal oracle ran in this slice. V31
replays only the retained historical annual inputs.

## Award-coverage owner decision

The previous branch path accepted an issuer-wide no-arrangements sentence without a same-date all-holder outstanding-award witness. V31 removes that path. The red regression and owner suite require a proxy passage that says no equity awards remain outstanding as of the exact common-share date.

The retained CVR DEF 14A accession `0000019871-26-000010`, primary `cvr-20260402.htm`, raw SHA-256 `5651f0b557a8c0db37f201c7afbd9724fd5252b5ad5592a926b7788f8f67b246`, says no stock awards or option awards were provided to executive officers and directors. It reports 966,132 common shares outstanding on 2026-03-13. It has no issuer-wide all-holder outstanding-award assertion for 2025-12-31 or the 2026-12-21 cutoff. CVR remains NO-GO.

The first unproved product judgment remains a valuation-eligible source package. The quarterly parser-preparation route still has no formal handoff into `AutomaticMappingRequestV1`, and V36 retains a partial/refusal Service result with 15 missing roles.
