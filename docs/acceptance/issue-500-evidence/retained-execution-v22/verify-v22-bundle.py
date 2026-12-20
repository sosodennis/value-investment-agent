from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fundamental_service.serialization import sha256_digest

ROOT = Path(__file__).parent
PACKAGE = Path("fundamental-service/src/fundamental_service")
RESOURCES = PACKAGE / "resources"


def read(relative: str) -> object:
    return json.loads((ROOT / relative).read_bytes())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


freeze = read("source-freeze.json")
executing = read("executing-sources-frozen.json")
actual = {
    name: hashlib.sha256((PACKAGE / name).read_bytes()).hexdigest()
    for name in executing
}
require(actual == executing, "current executing source bytes differ from V22 freeze")
require(
    sha256_digest(executing) == freeze["executing_closure_digest"],
    "V22 executing closure digest differs",
)
require(
    freeze["candidate_revision"] == "34217fca4e6f929ef974d9cee7a33bd324b7e960",
    "candidate source revision differs",
)
require(
    set(json.loads((ROOT / "changed-executing-sources.json").read_bytes()))
    == {"preparation_runner.py"},
    "V22 changed source set differs",
)

v21_path = RESOURCES / "retained-annual-mapping-31b-execution-500-v21.json"
v22_path = RESOURCES / "retained-annual-mapping-31b-execution-500-v22.json"
v21_raw = v21_path.read_bytes()
v22_raw = v22_path.read_bytes()
v21 = json.loads(v21_raw)
v22 = json.loads(v22_raw)
require(
    hashlib.sha256(v21_raw).hexdigest()
    == "fac88c220b943c1e3065ebc03f9fce3684393a7e04711d68d5561b591ee38507",
    "immutable V21 predecessor differs",
)
require(
    v22_raw == (ROOT / "candidate-resource.json").read_bytes(),
    "installed V22 resource differs from candidate resource",
)
require(
    v22_raw == (ROOT / "final-resource.json").read_bytes(),
    "final V22 resource differs from candidate resource",
)
require(
    v22["qualification_id"] == "issue500-original31b-execution-v22", "V22 id differs"
)
require(v22["executing_sources"] == executing, "V22 resource source map differs")
require(
    v22["executing_closure_digest"] == sha256_digest(executing), "V22 closure differs"
)
require(
    v22["executing_sources"].keys() >= v21["executing_sources"].keys(),
    "V22 does not extend V21",
)

candidate_input = read("candidate/qualification-input.json")
official_input = read("official/qualification-input.json")
candidate_output = read("candidate/qualification-output.json")
official_output = read("official/qualification-output.json")
candidate_sources = read("candidate/qualification-executing-sources.json")
official_sources = read("official/qualification-executing-sources.json")
require(
    candidate_input == official_input, "candidate and loader input witnesses differ"
)
require(
    candidate_output == official_output, "candidate and loader mapping outputs differ"
)
require(
    candidate_sources == official_sources == executing,
    "candidate and loader source maps differ",
)
require(
    sha256_digest(candidate_input) == v22["qualification_input_digest"],
    "input digest differs",
)
require(
    sha256_digest(candidate_output) == v22["qualification_output_digest"],
    "output digest differs",
)
require(
    len(candidate_output["decisions"]) == 500
    and candidate_output["statuses"] == {"abstain": 10, "approved": 490},
    "mapping decision cohort differs",
)

candidate_history = read("candidate/historical-output.json")
official_history = read("official/historical-output.json")
require(
    candidate_history["status"] == official_history["status"] == "PASS",
    "history replay failed",
)
require(
    candidate_history["cases"] == official_history["cases"],
    "historical replay outputs differ",
)
require(len(official_history["cases"]) == 4, "publication count differs")
require(
    sum(len(case["v1_classifications"]) for case in official_history["cases"]) == 20,
    "classification count differs",
)

print(
    json.dumps(
        {
            "protocol": "issue500-retained-annual-v22-verification-v1",
            "predecessor": "issue500-original31b-execution-v21",
            "successor": v22["qualification_id"],
            "resource_sha256": hashlib.sha256(v22_raw).hexdigest(),
            "source_count": len(executing),
            "closure_digest": sha256_digest(executing),
            "mapping_decisions": len(candidate_output["decisions"]),
            "mapping_statuses": candidate_output["statuses"],
            "publications": len(official_history["cases"]),
            "classifications": sum(
                len(case["v1_classifications"]) for case in official_history["cases"]
            ),
            "candidate_loader_match": True,
            "authority": "no new filing, mapping, release, publication or valuation authority",
        },
        sort_keys=True,
    )
)
