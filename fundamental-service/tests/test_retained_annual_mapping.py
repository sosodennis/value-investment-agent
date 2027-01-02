import hashlib
import inspect
import json
from pathlib import Path

import fundamental_service.retained_annual_mapping as retained
import pytest
from fundamental_service.automatic_mapping import evaluate_automatic_mapping
from fundamental_service.data_releases import DataReleaseError
from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy
from fundamental_service.serialization import sha256_digest


def certificate():
    return json.loads(
        (
            Path(__file__).parents[1]
            / "src/fundamental_service/resources/retained-annual-mapping-31b.json"
        ).read_bytes()
    )


def test_v78_resource_uses_a_supported_qualification_id():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v78.json"
    ).read_bytes()

    qualification = retained.RetainedAnnualExecutionQualificationV1.model_validate_json(
        raw
    )

    assert qualification.qualification_id == "issue500-original31b-execution-v78"


def test_v79_resource_uses_a_supported_qualification_id():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v79.json"
    ).read_bytes()

    qualification = retained.RetainedAnnualExecutionQualificationV1.model_validate_json(
        raw
    )

    assert qualification.qualification_id == "issue500-original31b-execution-v79"


def test_v80_resource_uses_a_supported_qualification_id():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v80.json"
    ).read_bytes()

    qualification = retained.RetainedAnnualExecutionQualificationV1.model_validate_json(
        raw
    )

    assert qualification.qualification_id == "issue500-original31b-execution-v80"


def _assert_latest_successor_chain(resource_root, v71, policy):
    v72_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v72.json"
    ).read_bytes()
    v72 = json.loads(v72_raw)
    assert hashlib.sha256(v72_raw).hexdigest() == (
        retained._QUARTERLY_ACCOUNTING_V72_QUALIFICATION_SHA256
    )
    assert v72["qualification_id"] == "issue500-original31b-execution-v72"
    assert v72["executing_sources"].keys() == v71["executing_sources"].keys() | {
        "quarterly_accounting_contracts.py",
    }
    assert {
        source
        for source, digest in v71["executing_sources"].items()
        if digest != v72["executing_sources"][source]
    } == {"quarterly_capital_fact_set.py", "quarterly_mapping.py"}
    v73_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v73.json"
    ).read_bytes()
    v73 = json.loads(v73_raw)
    assert hashlib.sha256(v73_raw).hexdigest() == (
        retained._METADATA_BUDGET_V73_QUALIFICATION_SHA256
    )
    assert v73["qualification_id"] == "issue500-original31b-execution-v73"
    assert v73["executing_sources"].keys() == v72["executing_sources"].keys() | {
        "metadata_budget.py",
    }
    assert {
        source
        for source, digest in v72["executing_sources"].items()
        if digest != v73["executing_sources"][source]
    } == {"metadata.py"}
    v74_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v74.json"
    ).read_bytes()
    v74 = json.loads(v74_raw)
    assert hashlib.sha256(v74_raw).hexdigest() == (
        retained._MAPPING_COMPUTATION_V74_QUALIFICATION_SHA256
    )
    assert v74["qualification_id"] == "issue500-original31b-execution-v74"
    assert v74["executing_sources"].keys() == v73["executing_sources"].keys()
    assert {
        source
        for source, digest in v73["executing_sources"].items()
        if digest != v74["executing_sources"][source]
    } == {"mapping_computation.py"}
    v75_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v75.json"
    ).read_bytes()
    v75 = json.loads(v75_raw)
    assert hashlib.sha256(v75_raw).hexdigest() == (
        retained._MAPPING_EVIDENCE_V75_QUALIFICATION_SHA256
    )
    assert v75["qualification_id"] == "issue500-original31b-execution-v75"
    assert v75["executing_sources"].keys() == v74["executing_sources"].keys()
    assert {
        source
        for source, digest in v74["executing_sources"].items()
        if digest != v75["executing_sources"][source]
    } == {"automatic_mapping.py", "automatic_mapping_evidence.py"}
    v76_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v76.json"
    ).read_bytes()
    v76 = json.loads(v76_raw)
    assert hashlib.sha256(v76_raw).hexdigest() == (
        retained._PARSER_OUTPUT_V76_QUALIFICATION_SHA256
    )
    assert v76["qualification_id"] == "issue500-original31b-execution-v76"
    assert v76["executing_sources"].keys() == v75["executing_sources"].keys() | {
        "parser_output_contracts.py",
    }
    assert {
        source
        for source, digest in v75["executing_sources"].items()
        if digest != v76["executing_sources"][source]
    } == {
        "accounting_roles.py",
        "arelle_parser.py",
        "automatic_mapping.py",
        "award_disclosures.py",
    }
    v77_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v77.json"
    ).read_bytes()
    v77 = json.loads(v77_raw)
    assert hashlib.sha256(v77_raw).hexdigest() == (
        retained._CLEAN_CAPABILITY_CUTOVER_V77_QUALIFICATION_SHA256
    )
    assert v77["qualification_id"] == "issue500-original31b-execution-v77"
    assert v77["executing_sources"].keys() == v76["executing_sources"].keys()
    assert {
        source
        for source, digest in v76["executing_sources"].items()
        if digest != v77["executing_sources"][source]
    } == {
        "app.py",
        "automatic_data_release.py",
        "equity_award_evidence.py",
        "issuer_classification.py",
        "metadata.py",
        "preparation_runner.py",
        "sec_classification_source.py",
        "sec_jurisdiction_source.py",
        "statement_issuer_scope.py",
    }
    v78_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v78.json"
    ).read_bytes()
    v78 = json.loads(v78_raw)
    assert hashlib.sha256(v78_raw).hexdigest() == (
        retained._CLEAN_SYMBOL_CUTOVER_V78_QUALIFICATION_SHA256
    )
    assert v78["qualification_id"] == "issue500-original31b-execution-v78"
    assert v78["executing_sources"].keys() == v77["executing_sources"].keys()
    assert {
        source
        for source, digest in v77["executing_sources"].items()
        if digest != v78["executing_sources"][source]
    } == set(retained._CLEAN_SYMBOL_CUTOVER_V78_CHANGED_SOURCES)
    v79_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v79.json"
    ).read_bytes()
    v79 = json.loads(v79_raw)
    assert hashlib.sha256(v79_raw).hexdigest() == (
        retained._CLEAN_SYMBOL_CUTOVER_V79_QUALIFICATION_SHA256
    )
    assert v79["qualification_id"] == "issue500-original31b-execution-v79"
    assert v79["executing_sources"].keys() == v78["executing_sources"].keys()
    assert {
        source
        for source, digest in v78["executing_sources"].items()
        if digest != v79["executing_sources"][source]
    } == set(retained._CLEAN_SYMBOL_CUTOVER_V79_CHANGED_SOURCES)
    v80_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v80.json"
    ).read_bytes()
    v80 = json.loads(v80_raw)
    assert hashlib.sha256(v80_raw).hexdigest() == (
        retained._CLEAN_SYMBOL_CUTOVER_V80_QUALIFICATION_SHA256
    )
    assert v80["qualification_id"] == "issue500-original31b-execution-v80"
    assert v80["executing_sources"].keys() == v79["executing_sources"].keys()
    assert {
        source
        for source, digest in v79["executing_sources"].items()
        if digest != v80["executing_sources"][source]
    } == set(retained._CLEAN_SYMBOL_CUTOVER_V80_CHANGED_SOURCES)
    assert policy._executing_sources == v80["executing_sources"]


def test_retained_policy_is_exact_deployment_owned_and_public_evaluator_stays_current():
    descriptor = certificate()
    policy = retained_annual_mapping_policy()
    assert policy.policy_digest == sha256_digest(descriptor["original_policy"])
    assert len(descriptor["original_policy"]["sources"]) == 51
    assert len(descriptor["manifest_digests"]) == 4
    resource_root = Path(__file__).parents[1] / "src/fundamental_service/resources"
    primary_path = resource_root / "retained-annual-mapping-31b-execution-632.json"
    primary_raw = primary_path.read_bytes()
    primary = json.loads(primary_raw)
    assert (
        hashlib.sha256(primary_raw).hexdigest()
        == "04a385766173d97c57dbfb320eab405efb4a32bc7303ba884028925de64c9db3"
    )
    typed_dimension_path = (
        resource_root / "retained-annual-mapping-31b-execution-662.json"
    )
    typed_dimension_raw = typed_dimension_path.read_bytes()
    typed_dimension = json.loads(typed_dimension_raw)
    assert (
        hashlib.sha256(typed_dimension_raw).hexdigest()
        == "7ae97b57a9072731022a2dcf3151d819dfec5be331432f67aa34159a7f1ad8b5"
    )
    continuation = json.loads(
        (
            Path(__file__).parents[1]
            / "src/fundamental_service/resources/retained-annual-mapping-31b-execution-639.json"
        ).read_bytes()
    )
    assert primary["qualification_id"] == "issue632-original31b-execution-v1"
    assert set(continuation["executing_sources"]) <= set(primary["executing_sources"])
    assert typed_dimension["qualification_id"] == "issue662-original31b-execution-v1"
    assert set(primary["executing_sources"]) <= set(
        typed_dimension["executing_sources"]
    )
    bridge_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500.json"
    ).read_bytes()
    assert (
        hashlib.sha256(bridge_raw).hexdigest()
        == "b1980666218f1e58c25f541f95b7e3d98574c29df04d139ceb502da1f1581134"
    )
    bridge = json.loads(bridge_raw)
    assert bridge["qualification_id"] == "issue500-original31b-execution-v1"
    assert set(typed_dimension["executing_sources"]) <= set(bridge["executing_sources"])
    successor_path = resource_root / "retained-annual-mapping-31b-execution-500-v2.json"
    successor_raw = successor_path.read_bytes()
    assert (
        hashlib.sha256(successor_raw).hexdigest()
        == "4d315a42c1ed0918e9036ff4ef943427dcb48a4b0d9736557f471b36969944ff"
    )
    successor = json.loads(successor_raw)
    assert successor["qualification_id"] == "issue500-original31b-execution-v2"
    assert set(bridge["executing_sources"]) <= set(successor["executing_sources"])
    final_path = resource_root / "retained-annual-mapping-31b-execution-500-v4.json"
    final_raw = final_path.read_bytes()
    assert (
        hashlib.sha256(final_raw).hexdigest()
        == retained._BRIDGE_AUTOMATIC_COVERAGE_QUALIFICATION_SHA256
    )
    final = json.loads(final_raw)
    assert final["qualification_id"] == "issue500-original31b-execution-v4"
    assert set(successor["executing_sources"]) <= set(final["executing_sources"])
    reviewed_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v5.json"
    ).read_bytes()
    assert (
        hashlib.sha256(reviewed_raw).hexdigest()
        == retained._BRIDGE_COVERAGE_REVIEW_QUALIFICATION_SHA256
    )
    reviewed = json.loads(reviewed_raw)
    assert reviewed["qualification_id"] == "issue500-original31b-execution-v5"
    assert set(final["executing_sources"]) <= set(reviewed["executing_sources"])
    direct_award_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v9.json"
    ).read_bytes()
    assert (
        hashlib.sha256(direct_award_raw).hexdigest()
        == retained._BRIDGE_DIRECT_AWARD_QUALIFICATION_SHA256
    )
    direct_award = json.loads(direct_award_raw)
    assert direct_award["qualification_id"] == "issue500-original31b-execution-v9"
    assert set(reviewed["executing_sources"]) <= set(direct_award["executing_sources"])
    successor_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v10.json"
    ).read_bytes()
    successor = json.loads(successor_raw)
    assert (
        hashlib.sha256(successor_raw).hexdigest()
        == retained._BRIDGE_DIRECT_AWARD_V10_QUALIFICATION_SHA256
    )
    assert successor["qualification_id"] == "issue500-original31b-execution-v10"
    assert set(direct_award["executing_sources"]) <= set(successor["executing_sources"])
    latest_path = resource_root / "retained-annual-mapping-31b-execution-500-v11.json"
    latest_raw = latest_path.read_bytes()
    latest = json.loads(latest_raw)
    assert (
        hashlib.sha256(latest_raw).hexdigest()
        == retained._BRIDGE_DIRECT_AWARD_V11_QUALIFICATION_SHA256
    )
    assert latest["qualification_id"] == "issue500-original31b-execution-v11"
    assert set(successor["executing_sources"]) <= set(latest["executing_sources"])
    v12_path = resource_root / "retained-annual-mapping-31b-execution-500-v12.json"
    v12_raw = v12_path.read_bytes()
    assert hashlib.sha256(v12_raw).hexdigest() == (
        "cb8319b15931b90a5a681bbe40a259dc36670c95b146da54928aae4802dc95d9"
    )
    v12 = json.loads(v12_raw)
    assert v12["qualification_id"] == "issue500-original31b-execution-v12"
    assert set(latest["executing_sources"]) <= set(v12["executing_sources"])
    v13_path = resource_root / "retained-annual-mapping-31b-execution-500-v13.json"
    v13_raw = v13_path.read_bytes()
    assert hashlib.sha256(v13_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V13_QUALIFICATION_SHA256
    )
    v13 = json.loads(v13_raw)
    assert v13["qualification_id"] == "issue500-original31b-execution-v13"
    assert set(v12["executing_sources"]) <= set(v13["executing_sources"])
    v14_path = resource_root / "retained-annual-mapping-31b-execution-500-v14.json"
    v14_raw = v14_path.read_bytes()
    assert hashlib.sha256(v14_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V14_QUALIFICATION_SHA256
    )
    v14 = json.loads(v14_raw)
    assert v14["qualification_id"] == "issue500-original31b-execution-v14"
    assert set(v13["executing_sources"]) <= set(v14["executing_sources"])
    v15_path = resource_root / "retained-annual-mapping-31b-execution-500-v15.json"
    v15_raw = v15_path.read_bytes()
    assert hashlib.sha256(v15_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V15_QUALIFICATION_SHA256
    )
    v15 = json.loads(v15_raw)
    assert v15["qualification_id"] == "issue500-original31b-execution-v15"
    assert set(v14["executing_sources"]) <= set(v15["executing_sources"])
    v16_path = resource_root / "retained-annual-mapping-31b-execution-500-v16.json"
    v16_raw = v16_path.read_bytes()
    assert hashlib.sha256(v16_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V16_QUALIFICATION_SHA256
    )
    v16 = json.loads(v16_raw)
    assert v16["qualification_id"] == "issue500-original31b-execution-v16"
    assert set(v15["executing_sources"]) <= set(v16["executing_sources"])
    v17_path = resource_root / "retained-annual-mapping-31b-execution-500-v17.json"
    v17_raw = v17_path.read_bytes()
    assert hashlib.sha256(v17_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V17_QUALIFICATION_SHA256
    )
    v17 = json.loads(v17_raw)
    assert v17["qualification_id"] == "issue500-original31b-execution-v17"
    assert set(v16["executing_sources"]) <= set(v17["executing_sources"])
    v18_path = resource_root / "retained-annual-mapping-31b-execution-500-v18.json"
    v18_raw = v18_path.read_bytes()
    assert hashlib.sha256(v18_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V18_QUALIFICATION_SHA256
    )
    v18 = json.loads(v18_raw)
    assert v18["qualification_id"] == "issue500-original31b-execution-v18"
    assert set(v17["executing_sources"]) <= set(v18["executing_sources"])
    v19_path = resource_root / "retained-annual-mapping-31b-execution-500-v19.json"
    v19_raw = v19_path.read_bytes()
    assert hashlib.sha256(v19_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V19_QUALIFICATION_SHA256
    )
    v19 = json.loads(v19_raw)
    assert v19["qualification_id"] == "issue500-original31b-execution-v19"
    assert set(v18["executing_sources"]) <= set(v19["executing_sources"])
    v20_path = resource_root / "retained-annual-mapping-31b-execution-500-v20.json"
    v20_raw = v20_path.read_bytes()
    assert hashlib.sha256(v20_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V20_QUALIFICATION_SHA256
    )
    v20 = json.loads(v20_raw)
    assert v20["qualification_id"] == "issue500-original31b-execution-v20"
    assert set(v19["executing_sources"]) <= set(v20["executing_sources"])
    v21_path = resource_root / "retained-annual-mapping-31b-execution-500-v21.json"
    v21_raw = v21_path.read_bytes()
    assert hashlib.sha256(v21_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V21_QUALIFICATION_SHA256
    )
    v21 = json.loads(v21_raw)
    assert v21["qualification_id"] == "issue500-original31b-execution-v21"
    assert set(v20["executing_sources"]) <= set(v21["executing_sources"])
    v22_path = resource_root / "retained-annual-mapping-31b-execution-500-v22.json"
    v22_raw = v22_path.read_bytes()
    assert hashlib.sha256(v22_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V22_QUALIFICATION_SHA256
    )
    v22 = json.loads(v22_raw)
    assert v22["qualification_id"] == "issue500-original31b-execution-v22"
    assert set(v21["executing_sources"]) <= set(v22["executing_sources"])
    v23_path = resource_root / "retained-annual-mapping-31b-execution-500-v23.json"
    v23_raw = v23_path.read_bytes()
    assert hashlib.sha256(v23_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V23_QUALIFICATION_SHA256
    )
    v23 = json.loads(v23_raw)
    assert v23["qualification_id"] == "issue500-original31b-execution-v23"
    assert set(v22["executing_sources"]) <= set(v23["executing_sources"])
    v24_path = resource_root / "retained-annual-mapping-31b-execution-500-v24.json"
    v24_raw = v24_path.read_bytes()
    assert hashlib.sha256(v24_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V24_QUALIFICATION_SHA256
    )
    v24 = json.loads(v24_raw)
    assert v24["qualification_id"] == "issue500-original31b-execution-v24"
    assert set(v23["executing_sources"]) <= set(v24["executing_sources"])
    v25_path = resource_root / "retained-annual-mapping-31b-execution-500-v25.json"
    v25_raw = v25_path.read_bytes()
    assert hashlib.sha256(v25_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V25_QUALIFICATION_SHA256
    )
    v25 = json.loads(v25_raw)
    assert v25["qualification_id"] == "issue500-original31b-execution-v25"
    assert set(v24["executing_sources"]) <= set(v25["executing_sources"])
    v26_path = resource_root / "retained-annual-mapping-31b-execution-500-v26.json"
    v26_raw = v26_path.read_bytes()
    assert hashlib.sha256(v26_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V26_QUALIFICATION_SHA256
    )
    v26 = json.loads(v26_raw)
    assert v26["qualification_id"] == "issue500-original31b-execution-v26"
    assert set(v25["executing_sources"]) <= set(v26["executing_sources"])
    v27_path = resource_root / "retained-annual-mapping-31b-execution-500-v27.json"
    v27_raw = v27_path.read_bytes()
    assert hashlib.sha256(v27_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V27_QUALIFICATION_SHA256
    )
    v27 = json.loads(v27_raw)
    assert v27["qualification_id"] == "issue500-original31b-execution-v27"
    assert set(v26["executing_sources"]) <= set(v27["executing_sources"])
    v28_path = resource_root / "retained-annual-mapping-31b-execution-500-v28.json"
    v28_raw = v28_path.read_bytes()
    assert hashlib.sha256(v28_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V28_QUALIFICATION_SHA256
    )
    v28 = json.loads(v28_raw)
    assert v28["qualification_id"] == "issue500-original31b-execution-v28"
    assert set(v27["executing_sources"]) <= set(v28["executing_sources"])
    v29_path = resource_root / "retained-annual-mapping-31b-execution-500-v29.json"
    v29_raw = v29_path.read_bytes()
    assert hashlib.sha256(v29_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V29_QUALIFICATION_SHA256
    )
    v29 = json.loads(v29_raw)
    assert v29["qualification_id"] == "issue500-original31b-execution-v29"
    assert set(v28["executing_sources"]) <= set(v29["executing_sources"])
    v30_path = resource_root / "retained-annual-mapping-31b-execution-500-v30.json"
    v30_raw = v30_path.read_bytes()
    assert hashlib.sha256(v30_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V30_QUALIFICATION_SHA256
    )
    v30 = json.loads(v30_raw)
    assert v30["qualification_id"] == "issue500-original31b-execution-v30"
    assert set(v29["executing_sources"]) <= set(v30["executing_sources"])
    v31_path = resource_root / "retained-annual-mapping-31b-execution-500-v31.json"
    v31_raw = v31_path.read_bytes()
    assert hashlib.sha256(v31_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V31_QUALIFICATION_SHA256
    )
    v31 = json.loads(v31_raw)
    assert v31["qualification_id"] == "issue500-original31b-execution-v31"
    assert set(v30["executing_sources"]) <= set(v31["executing_sources"])
    v32_path = resource_root / "retained-annual-mapping-31b-execution-500-v32.json"
    v32_raw = v32_path.read_bytes()
    assert hashlib.sha256(v32_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V32_QUALIFICATION_SHA256
    )
    v32 = json.loads(v32_raw)
    assert v32["qualification_id"] == "issue500-original31b-execution-v32"
    assert set(v31["executing_sources"]) <= set(v32["executing_sources"])
    v33_path = resource_root / "retained-annual-mapping-31b-execution-500-v33.json"
    v33_raw = v33_path.read_bytes()
    assert hashlib.sha256(v33_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V33_QUALIFICATION_SHA256
    )
    v33 = json.loads(v33_raw)
    assert v33["qualification_id"] == "issue500-original31b-execution-v33"
    assert set(v32["executing_sources"]) <= set(v33["executing_sources"])
    v34_path = resource_root / "retained-annual-mapping-31b-execution-500-v34.json"
    v34_raw = v34_path.read_bytes()
    assert hashlib.sha256(v34_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V34_QUALIFICATION_SHA256
    )
    v34 = json.loads(v34_raw)
    assert v34["qualification_id"] == "issue500-original31b-execution-v34"
    assert set(v33["executing_sources"]) <= set(v34["executing_sources"])
    v35_path = resource_root / "retained-annual-mapping-31b-execution-500-v35.json"
    v35_raw = v35_path.read_bytes()
    assert hashlib.sha256(v35_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V35_QUALIFICATION_SHA256
    )
    v35 = json.loads(v35_raw)
    assert v35["qualification_id"] == "issue500-original31b-execution-v35"
    assert set(v34["executing_sources"]) <= set(v35["executing_sources"])
    v36_path = resource_root / "retained-annual-mapping-31b-execution-500-v36.json"
    v36_raw = v36_path.read_bytes()
    assert hashlib.sha256(v36_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V36_QUALIFICATION_SHA256
    )
    v36 = json.loads(v36_raw)
    assert v36["qualification_id"] == "issue500-original31b-execution-v36"
    assert set(v35["executing_sources"]) <= set(v36["executing_sources"])
    v37_path = resource_root / "retained-annual-mapping-31b-execution-500-v37.json"
    v37_raw = v37_path.read_bytes()
    assert hashlib.sha256(v37_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V37_QUALIFICATION_SHA256
    )
    v37 = json.loads(v37_raw)
    assert v37["qualification_id"] == "issue500-original31b-execution-v37"
    assert set(v36["executing_sources"]) <= set(v37["executing_sources"])
    v38_path = resource_root / "retained-annual-mapping-31b-execution-500-v38.json"
    v38_raw = v38_path.read_bytes()
    assert hashlib.sha256(v38_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V38_QUALIFICATION_SHA256
    )
    v38 = json.loads(v38_raw)
    assert v38["qualification_id"] == "issue500-original31b-execution-v38"
    assert set(v37["executing_sources"]) <= set(v38["executing_sources"])
    v39_path = resource_root / "retained-annual-mapping-31b-execution-500-v39.json"
    v39_raw = v39_path.read_bytes()
    assert hashlib.sha256(v39_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V39_QUALIFICATION_SHA256
    )
    v39 = json.loads(v39_raw)
    assert v39["qualification_id"] == "issue500-original31b-execution-v39"
    assert set(v38["executing_sources"]) <= set(v39["executing_sources"])
    v40_path = resource_root / "retained-annual-mapping-31b-execution-500-v40.json"
    v40_raw = v40_path.read_bytes()
    assert hashlib.sha256(v40_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V40_QUALIFICATION_SHA256
    )
    v40 = json.loads(v40_raw)
    assert v40["qualification_id"] == "issue500-original31b-execution-v40"
    assert set(v39["executing_sources"]) <= set(v40["executing_sources"])
    v41_path = resource_root / "retained-annual-mapping-31b-execution-500-v41.json"
    v41_raw = v41_path.read_bytes()
    assert hashlib.sha256(v41_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V41_QUALIFICATION_SHA256
    )
    v41 = json.loads(v41_raw)
    assert v41["qualification_id"] == "issue500-original31b-execution-v41"
    assert set(v40["executing_sources"]) <= set(v41["executing_sources"])
    v42_path = resource_root / "retained-annual-mapping-31b-execution-500-v42.json"
    v42_raw = v42_path.read_bytes()
    assert hashlib.sha256(v42_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V42_QUALIFICATION_SHA256
    )
    v42 = json.loads(v42_raw)
    assert v42["qualification_id"] == "issue500-original31b-execution-v42"
    assert set(v41["executing_sources"]) <= set(v42["executing_sources"])
    v43_path = resource_root / "retained-annual-mapping-31b-execution-500-v43.json"
    v43_raw = v43_path.read_bytes()
    assert hashlib.sha256(v43_raw).hexdigest() == (
        "97c07c6886a774457aecf18bb85ac13226f49965941d0fafce6721f1e112a58c"
    )
    v43 = json.loads(v43_raw)
    assert v43["qualification_id"] == "issue500-original31b-execution-v43"
    assert set(v42["executing_sources"]) <= set(v43["executing_sources"])
    v44_path = resource_root / "retained-annual-mapping-31b-execution-500-v44.json"
    v44_raw = v44_path.read_bytes()
    assert hashlib.sha256(v44_raw).hexdigest() == (
        "454df1f3845ed76a88d68c33a7ccb61bc8185c0466791d2a78995ca09c1ba830"
    )
    v44 = json.loads(v44_raw)
    assert v44["qualification_id"] == "issue500-original31b-execution-v44"
    assert set(v43["executing_sources"]) <= set(v44["executing_sources"])
    v45_path = resource_root / "retained-annual-mapping-31b-execution-500-v45.json"
    v45_raw = v45_path.read_bytes()
    assert hashlib.sha256(v45_raw).hexdigest() == (
        "af71f3e88e9561c22357e1cf790428948e42812c4c16f4318f8ad09b086bdeb7"
    )
    v45 = json.loads(v45_raw)
    assert v45["qualification_id"] == "issue500-original31b-execution-v45"
    assert set(v44["executing_sources"]) <= set(v45["executing_sources"])
    v46_path = resource_root / "retained-annual-mapping-31b-execution-500-v46.json"
    v46_raw = v46_path.read_bytes()
    assert hashlib.sha256(v46_raw).hexdigest() == (
        "84da8be5b9a04a84ffc8c47be98d74df62faae576181b26be5b815d1b6fd7c27"
    )
    v46 = json.loads(v46_raw)
    assert v46["qualification_id"] == "issue500-original31b-execution-v46"
    assert set(v45["executing_sources"]) <= set(v46["executing_sources"])
    v47_path = resource_root / "retained-annual-mapping-31b-execution-500-v47.json"
    v47_raw = v47_path.read_bytes()
    assert hashlib.sha256(v47_raw).hexdigest() == (
        "99c8a4fa6cdbbff67adaaa4837a593453dc83c46b50ff97eb2d1dc14ae8acdf2"
    )
    v47 = json.loads(v47_raw)
    assert v47["qualification_id"] == "issue500-original31b-execution-v47"
    assert set(v46["executing_sources"]) <= set(v47["executing_sources"])
    v48_path = resource_root / "retained-annual-mapping-31b-execution-500-v48.json"
    v48_raw = v48_path.read_bytes()
    assert hashlib.sha256(v48_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V48_QUALIFICATION_SHA256
    )
    v48 = json.loads(v48_raw)
    assert v48["qualification_id"] == "issue500-original31b-execution-v48"
    assert set(v47["executing_sources"]) <= set(v48["executing_sources"])
    v49_path = resource_root / "retained-annual-mapping-31b-execution-500-v49.json"
    v49_raw = v49_path.read_bytes()
    assert hashlib.sha256(v49_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V49_QUALIFICATION_SHA256
    )
    v49 = json.loads(v49_raw)
    assert v49["qualification_id"] == "issue500-original31b-execution-v49"
    assert set(v48["executing_sources"]) <= set(v49["executing_sources"])
    v50_path = resource_root / "retained-annual-mapping-31b-execution-500-v50.json"
    v50_raw = v50_path.read_bytes()
    assert hashlib.sha256(v50_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V50_QUALIFICATION_SHA256
    )
    v50 = json.loads(v50_raw)
    assert v50["qualification_id"] == "issue500-original31b-execution-v50"
    assert set(v49["executing_sources"]) <= set(v50["executing_sources"])
    v51_path = resource_root / "retained-annual-mapping-31b-execution-500-v51.json"
    v51_raw = v51_path.read_bytes()
    assert hashlib.sha256(v51_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V51_QUALIFICATION_SHA256
    )
    v51 = json.loads(v51_raw)
    assert v51["qualification_id"] == "issue500-original31b-execution-v51"
    assert set(v50["executing_sources"]) <= set(v51["executing_sources"])
    assert "sec_identity_resolution.py" in v51["executing_sources"]
    v52_path = resource_root / "retained-annual-mapping-31b-execution-500-v52.json"
    v52_raw = v52_path.read_bytes()
    assert hashlib.sha256(v52_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V52_QUALIFICATION_SHA256
    )
    v52 = json.loads(v52_raw)
    assert v52["qualification_id"] == "issue500-original31b-execution-v52"
    assert set(v51["executing_sources"]) <= set(v52["executing_sources"])
    assert "q3_asset_perimeter_mapping.py" in v52["executing_sources"]
    assert "q3_lease_mapping.py" in v52["executing_sources"]
    assert "q3_noncontrolling_interest_mapping.py" in v52["executing_sources"]
    v53_path = resource_root / "retained-annual-mapping-31b-execution-500-v53.json"
    v53_raw = v53_path.read_bytes()
    assert hashlib.sha256(v53_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V53_QUALIFICATION_SHA256
    )
    v53 = json.loads(v53_raw)
    assert v53["qualification_id"] == "issue500-original31b-execution-v53"
    assert set(v52["executing_sources"]) <= set(v53["executing_sources"])
    assert "valuation_preparation.py" in v53["executing_sources"]
    v54_path = resource_root / "retained-annual-mapping-31b-execution-500-v54.json"
    v54_raw = v54_path.read_bytes()
    assert hashlib.sha256(v54_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V54_QUALIFICATION_SHA256
    )
    v54 = json.loads(v54_raw)
    assert v54["qualification_id"] == "issue500-original31b-execution-v54"
    assert set(v53["executing_sources"]) <= set(v54["executing_sources"])
    v55_path = resource_root / "retained-annual-mapping-31b-execution-500-v55.json"
    v55_raw = v55_path.read_bytes()
    assert hashlib.sha256(v55_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V55_QUALIFICATION_SHA256
    )
    v55 = json.loads(v55_raw)
    assert v55["qualification_id"] == "issue500-original31b-execution-v55"
    assert set(v54["executing_sources"]) == set(v55["executing_sources"])
    assert (
        v54["executing_sources"]["equity_coverage.py"]
        != (v55["executing_sources"]["equity_coverage.py"])
    )
    v56_path = resource_root / "retained-annual-mapping-31b-execution-500-v56.json"
    v56_raw = v56_path.read_bytes()
    assert hashlib.sha256(v56_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V56_QUALIFICATION_SHA256
    )
    v56 = json.loads(v56_raw)
    assert v56["qualification_id"] == "issue500-original31b-execution-v56"
    assert v55["executing_sources"].keys() == v56["executing_sources"].keys()
    assert {
        source
        for source, digest in v55["executing_sources"].items()
        if digest != v56["executing_sources"][source]
    } == {"equity_coverage.py"}
    v58_path = resource_root / "retained-annual-mapping-31b-execution-500-v58.json"
    v58_raw = v58_path.read_bytes()
    assert hashlib.sha256(v58_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V58_QUALIFICATION_SHA256
    )
    v58 = json.loads(v58_raw)
    assert v58["qualification_id"] == "issue500-original31b-execution-v58"
    assert v56["executing_sources"].keys() == v58["executing_sources"].keys()
    assert {
        source
        for source, digest in v56["executing_sources"].items()
        if digest != v58["executing_sources"][source]
    } == {"equity_coverage.py", "valuation_preparation.py"}
    v59_path = resource_root / "retained-annual-mapping-31b-execution-500-v59.json"
    v59_raw = v59_path.read_bytes()
    assert hashlib.sha256(v59_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V59_QUALIFICATION_SHA256
    )
    v59 = json.loads(v59_raw)
    assert v59["qualification_id"] == "issue500-original31b-execution-v59"
    assert v58["executing_sources"] == v59["executing_sources"]
    v60_path = resource_root / "retained-annual-mapping-31b-execution-500-v60.json"
    v60_raw = v60_path.read_bytes()
    assert hashlib.sha256(v60_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V60_QUALIFICATION_SHA256
    )
    v60 = json.loads(v60_raw)
    assert v60["qualification_id"] == "issue500-original31b-execution-v60"
    assert v59["executing_sources"] == v60["executing_sources"]
    v61_path = resource_root / "retained-annual-mapping-31b-execution-500-v61.json"
    v61_raw = v61_path.read_bytes()
    assert hashlib.sha256(v61_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V61_QUALIFICATION_SHA256
    )
    v61 = json.loads(v61_raw)
    assert v61["qualification_id"] == "issue500-original31b-execution-v61"
    assert v60["executing_sources"].keys() == v61["executing_sources"].keys()
    assert {
        source
        for source, digest in v60["executing_sources"].items()
        if digest != v61["executing_sources"][source]
    } == {"valuation_preparation.py"}
    v62_path = resource_root / "retained-annual-mapping-31b-execution-500-v62.json"
    v62_raw = v62_path.read_bytes()
    assert hashlib.sha256(v62_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V62_QUALIFICATION_SHA256
    )
    v62 = json.loads(v62_raw)
    assert v62["qualification_id"] == "issue500-original31b-execution-v62"
    assert v61["executing_sources"].keys() == v62["executing_sources"].keys()
    assert {
        source
        for source, digest in v61["executing_sources"].items()
        if digest != v62["executing_sources"][source]
    } == {"valuation_preparation.py"}
    v63_path = resource_root / "retained-annual-mapping-31b-execution-500-v63.json"
    v63_raw = v63_path.read_bytes()
    assert hashlib.sha256(v63_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V63_QUALIFICATION_SHA256
    )
    v63 = json.loads(v63_raw)
    assert v63["qualification_id"] == "issue500-original31b-execution-v63"
    assert v62["executing_sources"].keys() == v63["executing_sources"].keys()
    assert {
        source
        for source, digest in v62["executing_sources"].items()
        if digest != v63["executing_sources"][source]
    } == {"equity_coverage.py"}
    v64_path = resource_root / "retained-annual-mapping-31b-execution-500-v64.json"
    v64_raw = v64_path.read_bytes()
    assert hashlib.sha256(v64_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V64_QUALIFICATION_SHA256
    )
    v64 = json.loads(v64_raw)
    assert v64["qualification_id"] == "issue500-original31b-execution-v64"
    assert v63["executing_sources"].keys() == v64["executing_sources"].keys()
    assert {
        source
        for source, digest in v63["executing_sources"].items()
        if digest != v64["executing_sources"][source]
    } == {"equity_coverage.py"}
    v66_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v66.json"
    ).read_bytes()
    assert hashlib.sha256(v66_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V66_QUALIFICATION_SHA256
    )
    v66 = json.loads(v66_raw)
    assert v66["qualification_id"] == "issue500-original31b-execution-v66"
    assert v64["executing_sources"].keys() == v66["executing_sources"].keys()
    assert {
        source
        for source, digest in v64["executing_sources"].items()
        if digest != v66["executing_sources"][source]
    } == {"equity_coverage.py"}
    v67_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v67.json"
    ).read_bytes()
    assert hashlib.sha256(v67_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V67_QUALIFICATION_SHA256
    )
    v67 = json.loads(v67_raw)
    assert v67["qualification_id"] == "issue500-original31b-execution-v67"
    assert v66["executing_sources"].keys() == v67["executing_sources"].keys()
    assert {
        source
        for source, digest in v66["executing_sources"].items()
        if digest != v67["executing_sources"][source]
    } == set()
    v68_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v68.json"
    ).read_bytes()
    assert hashlib.sha256(v68_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V68_QUALIFICATION_SHA256
    )
    v68 = json.loads(v68_raw)
    assert v68["qualification_id"] == "issue500-original31b-execution-v68"
    assert v67["executing_sources"].keys() == v68["executing_sources"].keys()
    assert {
        source
        for source, digest in v67["executing_sources"].items()
        if digest != v68["executing_sources"][source]
    } == {"equity_coverage.py"}
    v69_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v69.json"
    ).read_bytes()
    v69 = json.loads(v69_raw)
    assert hashlib.sha256(v69_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V69_QUALIFICATION_SHA256
    )
    assert v69["qualification_id"] == "issue500-original31b-execution-v69"
    assert v68["executing_sources"].keys() == v69["executing_sources"].keys()
    assert {
        source
        for source, digest in v68["executing_sources"].items()
        if digest != v69["executing_sources"][source]
    } == {"equity_coverage.py"}
    v70_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v70.json"
    ).read_bytes()
    v70 = json.loads(v70_raw)
    assert hashlib.sha256(v70_raw).hexdigest() == (
        retained._CLI_COMPOSITION_V70_QUALIFICATION_SHA256
    )
    assert v70["qualification_id"] == "issue500-original31b-execution-v70"
    assert v69["executing_sources"].keys() == v70["executing_sources"].keys()
    assert {
        source
        for source, digest in v69["executing_sources"].items()
        if digest != v70["executing_sources"][source]
    } == {"equity_coverage.py"}
    v71_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v71.json"
    ).read_bytes()
    v71 = json.loads(v71_raw)
    assert hashlib.sha256(v71_raw).hexdigest() == (
        retained._SOURCE_ERROR_V71_QUALIFICATION_SHA256
    )
    assert v71["qualification_id"] == "issue500-original31b-execution-v71"
    assert v71["executing_sources"].keys() == v70["executing_sources"].keys() | {
        "content_publication.py",
        "source_errors.py",
    }
    assert {
        source
        for source, digest in v70["executing_sources"].items()
        if digest != v71["executing_sources"][source]
    } == {"snapshots.py"}
    _assert_latest_successor_chain(resource_root, v71, policy)
    assert set(inspect.signature(evaluate_automatic_mapping).parameters) == {
        "request",
        "contents",
        "evidence_checks",
    }


@pytest.mark.parametrize(
    "source_name",
    [
        "automatic_mapping.py",
        "sec_identity_resolution.py",
        "xbrl_document_bytes.py",
        "content_publication.py",
        "source_errors.py",
        "quarterly_accounting_contracts.py",
        "metadata.py",
        "metadata_budget.py",
        "automatic_mapping_evidence.py",
        "parser_output_contracts.py",
        "mapping_computation.py",
        "arelle_parser.py",
        "snapshots.py",
        "quarterly_mapping.py",
        "automatic_data_release.py",
    ],
)
def test_changed_executing_source_refuses_without_running_mapping(
    monkeypatch, source_name
):
    policy = retained_annual_mapping_policy()
    original = Path.read_bytes

    def changed(path):
        raw = original(path)
        return raw + b"\n" if path.name == source_name else raw

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(DataReleaseError, match="not approved"):
        policy.finish()


def test_v77_execution_identity_refuses_symbol_cutover_sources():
    from fundamental_service.retained_annual_mapping import (
        RetainedAnnualMappingCertificateV1,
        RetainedAnnualMappingPolicy,
    )

    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    v77 = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v77.json"
        ).read_bytes()
    )
    prior_policy = RetainedAnnualMappingPolicy(
        RetainedAnnualMappingCertificateV1.model_validate(certificate()),
        approval=retained._APPROVED,
        executing_sources=v77["executing_sources"],
    )

    with pytest.raises(DataReleaseError, match="not approved"):
        prior_policy._require_current()


def test_v78_execution_identity_refuses_alias_cutover_sources():
    from fundamental_service.retained_annual_mapping import (
        RetainedAnnualMappingCertificateV1,
        RetainedAnnualMappingPolicy,
    )

    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    v78 = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v78.json"
        ).read_bytes()
    )
    prior_policy = RetainedAnnualMappingPolicy(
        RetainedAnnualMappingCertificateV1.model_validate(certificate()),
        approval=retained._APPROVED,
        executing_sources=v78["executing_sources"],
    )

    with pytest.raises(DataReleaseError, match="not approved"):
        prior_policy._require_current()


def test_v79_execution_identity_refuses_remaining_owner_reexports():
    from fundamental_service.retained_annual_mapping import (
        RetainedAnnualMappingCertificateV1,
        RetainedAnnualMappingPolicy,
    )

    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    v79 = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v79.json"
        ).read_bytes()
    )
    prior_policy = RetainedAnnualMappingPolicy(
        RetainedAnnualMappingCertificateV1.model_validate(certificate()),
        approval=retained._APPROVED,
        executing_sources=v79["executing_sources"],
    )

    with pytest.raises(DataReleaseError, match="not approved"):
        prior_policy._require_current()


def test_certificate_cannot_be_selected_from_untrusted_bytes(monkeypatch):
    original = Path.read_bytes

    def changed(path):
        raw = original(path)
        return raw + b" " if path.name == "retained-annual-mapping-31b.json" else raw

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(DataReleaseError, match="not approved"):
        retained_annual_mapping_policy()


def test_retained_policy_rejects_unknown_policy_or_wrong_source_or_manifest():
    from fundamental_service.statement_profiles import annual_statement_profile

    descriptor = certificate()
    policy = retained_annual_mapping_policy()
    profile = annual_statement_profile(
        executable_digest="1366c464dd6eaf91f5f948fe17e4758cf9087651e068d3dc3d996d6958eb3a95",
        profile_id="us-gaap-nonfinancial-annual-v1",
    )
    context = {
        "policy_digest": policy.policy_digest,
        "source_revision": descriptor["source_revision"],
        "manifest_digest": descriptor["manifest_digests"][0],
        "profile": profile,
        "mapping_version": descriptor["mapping_version"],
    }
    policy.require_context(**context)
    for field in (
        "policy_digest",
        "source_revision",
        "manifest_digest",
        "mapping_version",
    ):
        with pytest.raises(DataReleaseError):
            policy.require_context(**(context | {field: "unsupported"}))


def test_only_deployment_loader_can_issue_retained_capability():
    from fundamental_service.retained_annual_mapping import (
        RetainedAnnualMappingCertificateV1,
        RetainedAnnualMappingPolicy,
    )

    with pytest.raises(DataReleaseError):
        RetainedAnnualMappingPolicy(
            RetainedAnnualMappingCertificateV1.model_validate(certificate()),
            approval=object(),
        )


@pytest.mark.parametrize(
    "source", ["primary_statement_scope.py", "preparation_runner.py"]
)
def test_execution_qualification_preserves_original_certificate_and_refuses_new_dependency_drift(
    monkeypatch,
    source,
):
    root = Path(__file__).parent.parent / "src/fundamental_service"
    original = root / "resources/retained-annual-mapping-31b.json"
    assert (
        hashlib.sha256(original.read_bytes()).hexdigest()
        == "78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8"
    )
    policy = retained_annual_mapping_policy()
    read = Path.read_bytes

    def changed(path):
        raw = read(path)
        return raw + b"\n" if path.name == source else raw

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(DataReleaseError):
        policy.finish()


def test_v52_qualification_successor_covers_quarterly_owner_sources():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    predecessor = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v51.json"
        ).read_bytes()
    )
    resource_path = resource_root / "retained-annual-mapping-31b-execution-500-v52.json"
    raw = resource_path.read_bytes()
    successor = json.loads(raw)

    assert hashlib.sha256(raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V52_QUALIFICATION_SHA256
    )
    assert successor["qualification_id"] == "issue500-original31b-execution-v52"
    assert set(predecessor["executing_sources"]) <= set(successor["executing_sources"])
    assert "q3_asset_perimeter_mapping.py" in successor["executing_sources"]
    assert "q3_lease_mapping.py" in successor["executing_sources"]
    assert "q3_noncontrolling_interest_mapping.py" in successor["executing_sources"]


def test_v53_qualification_successor_covers_share_claims_owner_sources():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    predecessor = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v52.json"
        ).read_bytes()
    )
    resource_path = resource_root / "retained-annual-mapping-31b-execution-500-v53.json"
    raw = resource_path.read_bytes()
    successor = json.loads(raw)

    assert hashlib.sha256(raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V53_QUALIFICATION_SHA256
    )
    assert successor["qualification_id"] == "issue500-original31b-execution-v53"
    assert set(predecessor["executing_sources"]) <= set(successor["executing_sources"])
    assert "equity_award_evidence.py" in successor["executing_sources"]
    assert "equity_coverage.py" in successor["executing_sources"]
    assert "valuation_preparation.py" in successor["executing_sources"]


def test_v54_qualification_successor_covers_cutoff_share_claims_source_guard():
    resource_root = Path(__file__).resolve().parents[1] / (
        "src/fundamental_service/resources"
    )
    predecessor = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v53.json"
        ).read_bytes()
    )
    resource_path = resource_root / "retained-annual-mapping-31b-execution-500-v54.json"
    raw = resource_path.read_bytes()
    successor = json.loads(raw)

    assert hashlib.sha256(raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V54_QUALIFICATION_SHA256
    )
    assert successor["qualification_id"] == "issue500-original31b-execution-v54"
    assert set(predecessor["executing_sources"]) <= set(successor["executing_sources"])
    assert "equity_coverage.py" in successor["executing_sources"]


@pytest.mark.parametrize(
    "resource",
    [
        "retained-annual-mapping-31b-execution-602.json",
        "retained-annual-mapping-31b-execution-613.json",
        "retained-annual-mapping-31b-execution-612.json",
        "retained-annual-mapping-31b-execution-622.json",
        "retained-annual-mapping-31b-execution-621.json",
        "retained-annual-mapping-31b-execution-639.json",
        "retained-annual-mapping-31b-execution-632.json",
        "retained-annual-mapping-31b-execution-662.json",
        "retained-annual-mapping-31b-execution-500.json",
        "retained-annual-mapping-31b-execution-500-v2.json",
        "retained-annual-mapping-31b-execution-500-v3.json",
        "retained-annual-mapping-31b-execution-500-v4.json",
        "retained-annual-mapping-31b-execution-500-v5.json",
        "retained-annual-mapping-31b-execution-500-v9.json",
        "retained-annual-mapping-31b-execution-500-v10.json",
        "retained-annual-mapping-31b-execution-500-v11.json",
        "retained-annual-mapping-31b-execution-500-v13.json",
        "retained-annual-mapping-31b-execution-500-v14.json",
        "retained-annual-mapping-31b-execution-500-v44.json",
        "retained-annual-mapping-31b-execution-500-v45.json",
        "retained-annual-mapping-31b-execution-500-v46.json",
        "retained-annual-mapping-31b-execution-500-v47.json",
        "retained-annual-mapping-31b-execution-500-v48.json",
        "retained-annual-mapping-31b-execution-500-v49.json",
        "retained-annual-mapping-31b-execution-500-v50.json",
        "retained-annual-mapping-31b-execution-500-v51.json",
        "retained-annual-mapping-31b-execution-500-v52.json",
        "retained-annual-mapping-31b-execution-500-v53.json",
        "retained-annual-mapping-31b-execution-500-v54.json",
        "retained-annual-mapping-31b-execution-500-v55.json",
        "retained-annual-mapping-31b-execution-500-v56.json",
        "retained-annual-mapping-31b-execution-500-v58.json",
        "retained-annual-mapping-31b-execution-500-v59.json",
        "retained-annual-mapping-31b-execution-500-v60.json",
        "retained-annual-mapping-31b-execution-500-v61.json",
        "retained-annual-mapping-31b-execution-500-v62.json",
        "retained-annual-mapping-31b-execution-500-v63.json",
        "retained-annual-mapping-31b-execution-500-v64.json",
        "retained-annual-mapping-31b-execution-500-v66.json",
        "retained-annual-mapping-31b-execution-500-v67.json",
        "retained-annual-mapping-31b-execution-500-v68.json",
    ],
)
def test_execution_qualification_cannot_be_changed_by_untrusted_resource_bytes(
    monkeypatch,
    resource,
):
    read = Path.read_bytes

    def changed(path):
        raw = read(path)
        return raw + b" " if path.name == resource else raw

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(DataReleaseError):
        retained_annual_mapping_policy()


def test_current_retained_policy_uses_verified_v68_share_claims_successor():
    policy = retained_annual_mapping_policy()
    resource_root = Path(__file__).parents[1] / "src/fundamental_service/resources"
    v64 = json.loads(
        (
            resource_root / "retained-annual-mapping-31b-execution-500-v64.json"
        ).read_bytes()
    )
    v66_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v66.json"
    ).read_bytes()
    v66 = json.loads(v66_raw)

    assert hashlib.sha256(v66_raw).hexdigest() == (
        "1ad8f744d519e8d4a00af93ecfbabaa04c3f1176bda4957d3093677c6cce0c88"
    )
    assert v64["qualification_id"] == "issue500-original31b-execution-v64"
    assert v66["qualification_id"] == "issue500-original31b-execution-v66"
    assert v64["executing_sources"].keys() == v66["executing_sources"].keys()
    assert {
        source
        for source, digest in v64["executing_sources"].items()
        if digest != v66["executing_sources"][source]
    } == {"equity_coverage.py"}
    v67_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v67.json"
    ).read_bytes()
    v67 = json.loads(v67_raw)
    assert hashlib.sha256(v67_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V67_QUALIFICATION_SHA256
    )
    assert v67["qualification_id"] == "issue500-original31b-execution-v67"
    assert v66["executing_sources"] == v67["executing_sources"]
    v68_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v68.json"
    ).read_bytes()
    v68 = json.loads(v68_raw)
    assert hashlib.sha256(v68_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V68_QUALIFICATION_SHA256
    )
    assert v68["qualification_id"] == "issue500-original31b-execution-v68"
    assert v67["executing_sources"].keys() == v68["executing_sources"].keys()
    assert {
        source
        for source, digest in v67["executing_sources"].items()
        if digest != v68["executing_sources"][source]
    } == {"equity_coverage.py"}
    v69_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v69.json"
    ).read_bytes()
    v69 = json.loads(v69_raw)
    assert hashlib.sha256(v69_raw).hexdigest() == (
        retained._BRIDGE_DIRECT_AWARD_V69_QUALIFICATION_SHA256
    )
    assert v69["qualification_id"] == "issue500-original31b-execution-v69"
    assert v68["executing_sources"].keys() == v69["executing_sources"].keys()
    assert {
        source
        for source, digest in v68["executing_sources"].items()
        if digest != v69["executing_sources"][source]
    } == {"equity_coverage.py"}
    v70_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v70.json"
    ).read_bytes()
    v70 = json.loads(v70_raw)
    assert hashlib.sha256(v70_raw).hexdigest() == (
        retained._CLI_COMPOSITION_V70_QUALIFICATION_SHA256
    )
    assert v70["qualification_id"] == "issue500-original31b-execution-v70"
    assert v69["executing_sources"].keys() == v70["executing_sources"].keys()
    assert {
        source
        for source, digest in v69["executing_sources"].items()
        if digest != v70["executing_sources"][source]
    } == {"equity_coverage.py"}
    v71_raw = (
        resource_root / "retained-annual-mapping-31b-execution-500-v71.json"
    ).read_bytes()
    v71 = json.loads(v71_raw)
    assert hashlib.sha256(v71_raw).hexdigest() == (
        retained._SOURCE_ERROR_V71_QUALIFICATION_SHA256
    )
    assert v71["qualification_id"] == "issue500-original31b-execution-v71"
    assert v71["executing_sources"].keys() == v70["executing_sources"].keys() | {
        "content_publication.py",
        "source_errors.py",
    }
    assert {
        source
        for source, digest in v70["executing_sources"].items()
        if digest != v71["executing_sources"][source]
    } == {"snapshots.py"}
    _assert_latest_successor_chain(resource_root, v71, policy)
