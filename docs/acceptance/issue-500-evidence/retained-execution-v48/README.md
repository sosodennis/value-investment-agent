# V48 retained annual execution qualification

V48 requalifies the retained annual execution closure after adding ZIP-member
reading for the SEC XBRL parser and issuer-identity owners. It preserves V47 as
its predecessor and replays the existing retained populations.

## Identity and result

- Branch candidate revision `50c9aa2787592fd73f1c341a326ce8a0c547d053`.
- Base revision `f73adb40e719e18b99ad8e4548d88b68eff525f7`.
- Predecessor V47 resource SHA-256
  `99c8a4fa6cdbbff67adaaa4837a593453dc83c46b50ff97eb2d1dc14ae8acdf2`.
- V48 resource SHA-256
  `c6f4dd7278767787b55f08912de442e07e7f3e7898e91264f0b752927e522b72`.
- The 82-source execution closure digest is
  `30740e0de84cf4216aa89bfbed6f34928c76d81edf8f3f12c676e16fa988e356`.
- Candidate and installed-loader replays each reproduced 500 mapping
  decisions, 490 approved and 10 abstained. Mapping output SHA-256 is
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed-loader historical replays each reproduced four
  publications and 20 issuer classifications. Candidate historical output
  SHA-256 is `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`.
- The V48 verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

Changed executing sources are `arelle_parser.py`, `original_issuer.py`, and
`xbrl_statement_structure.py`. `xbrl_document_bytes.py` is the new executing
source. Its source-tamper refusal is covered through the retained policy owner
test.

## Verifier boundary

The verifier rehashes the qualification input and output, source freeze,
predecessor resource, role inventory, replay manifest and replay scripts,
candidate code identity, `uv.lock`, and private replay locator. It checks the
V48 resource source map byte-for-byte against the frozen and current source
maps, validates each changed-source transition, and calls the public retained
annual policy loader. That call exercises the installed loader's raw V48
resource SHA pin. A passing summary records both the verifier SHA-256 and the
private locator SHA-256.

The tamper tests accept one complete receipt chain and reject changes to
qualification input, qualification output, source freeze, replay manifest,
candidate identity, replay tool, lockfile, private locator, resource source
map, or the resource bytes pinned by the installed loader. The test harness
loads a complete copied Service package and confirms the imported package path
is the isolated copy.

## CVR result boundary

The V65 CVR FY2022 source-identity receipt remains bounded to accession
`0001193125-23-083675`, period end `2022-12-31`, and the retained parser-input
SHA-256 `22ebbc20cd1cd9eb385fee4f9657b262e858c2a2f444b80f1eb6ab2b7e12f10c`.
Issuer scope matched, while the first required financial role
`contract_assets` remained missing. The parser fix does not admit facts,
create a release, or establish an FCFF series.

PR #688's V47 candidate fact-set route still records a partial Q3 capital
result. The same-period all-holder award/convertible inventory, full capital
perimeter, approved quote policy, trusted release and full calculation remain
unproved. No workspace positive result or independent Decimal whole-bridge
oracle was run. Issue #500 remains OPEN and this PR remains Draft with
`Refs #500`.

## Commands and outcomes

Exact commands, working directory, and exit codes are in
[`command-receipts.txt`](command-receipts.txt). The annual owner suite passed
449 tests with one skipped. The parser and issuer suite passed 476 tests with
10 skipped. Pinned Ruff, Ruff format, mypy, architecture guard, and
`git diff --check` passed. No full Service, release, calculation, workspace,
or CI gate ran locally.
