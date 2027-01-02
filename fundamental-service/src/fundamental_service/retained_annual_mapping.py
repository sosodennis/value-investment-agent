"""Deployment-approved replay of one retained annual mapping policy."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, JsonValue

from .automatic_mapping import (
    AutomaticMappingDecisionV1,
    AutomaticMappingRequestV1,
    _evaluate_automatic_mapping,
    _MappingPolicyIdentity,
)
from .automatic_mapping_evidence import AutomaticMappingEvidenceChecks
from .data_releases import DataReleaseError
from .serialization import sha256_digest
from .statement_contracts import StatementProfileV1

_CERTIFICATE_SHA256 = "78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8"
_PRIOR_EXECUTION_QUALIFICATION_SHA256 = (
    "c75076e004cd44cc83df2cbdd8823886dd780f31d861968626b440a8b0605711"
)
_PREVIOUS_EXECUTION_QUALIFICATION_SHA256 = (
    "f886119362844f0e5a9bcd6dad2c80fb8177f207484510f9687f50e8bfbb15e8"
)
_EXECUTION_QUALIFICATION_SHA256 = (
    "fc3df43144e3ff8c46fb66953508079c42f1e2b88b4b0efd112516e52da4e659"
)
_DIRECT_REVENUE_QUALIFICATION_SHA256 = (
    "eb828e5905eaadb20624eabe6eeb7172edb3ff2c49edfb0979adf0bb60fcd5e7"
)
_ORIGINAL_JURISDICTION_QUALIFICATION_SHA256 = (
    "2e4b19c71d6f5b46ef5dbcdb80ff3f34fbb69cf94702e95188f549eb48da2685"
)
_CASH_CONTINUATION_QUALIFICATION_SHA256 = (
    "2b6e257428a2d4f3a00a1f84590584845fec13d152096878e47e4111683defe7"
)
_PRIMARY_STATEMENT_QUALIFICATION_SHA256 = (
    "04a385766173d97c57dbfb320eab405efb4a32bc7303ba884028925de64c9db3"
)
_TYPED_DIMENSION_QUALIFICATION_SHA256 = (
    "7ae97b57a9072731022a2dcf3151d819dfec5be331432f67aa34159a7f1ad8b5"
)
_BRIDGE_READINESS_QUALIFICATION_SHA256 = (
    "b1980666218f1e58c25f541f95b7e3d98574c29df04d139ceb502da1f1581134"
)
_BRIDGE_SUCCESSOR_QUALIFICATION_SHA256 = (
    "4d315a42c1ed0918e9036ff4ef943427dcb48a4b0d9736557f471b36969944ff"
)
_BRIDGE_FINAL_QUALIFICATION_SHA256 = (
    "d47b3410219186692ea51a94a58dd6d3f3f1b42b9aff9e3e19d26269be1b3843"
)
_BRIDGE_AUTOMATIC_COVERAGE_QUALIFICATION_SHA256 = (
    "01bf078c597833c6f3cede2f372aed31b846d23aff1139cab8cb4b1095a80eb3"
)
_BRIDGE_COVERAGE_REVIEW_QUALIFICATION_SHA256 = (
    "633db66a70484f2541cc17aa4a5b33fe86ad571738e167c36aacdf3391a287e1"
)
_BRIDGE_DIRECT_AWARD_QUALIFICATION_SHA256 = (
    "81f6616d9678837052d60d608f32634bcb4955723c4567516f8a80dd3f33054e"
)
_BRIDGE_DIRECT_AWARD_V10_QUALIFICATION_SHA256 = (
    "5abca02b40217addf99397b56517b887fa9e4da052f85b27733f8591d35c47d5"
)
_BRIDGE_DIRECT_AWARD_V11_QUALIFICATION_SHA256 = (
    "7e537f1d4dca3a4a40b5513958e3ffff80a4f13cdc10c13a9b6ac884dade6706"
)
_BRIDGE_DIRECT_AWARD_V12_QUALIFICATION_SHA256 = (
    "cb8319b15931b90a5a681bbe40a259dc36670c95b146da54928aae4802dc95d9"
)
_BRIDGE_DIRECT_AWARD_V13_QUALIFICATION_SHA256 = (
    "58ba1409e68e0e5ebb36c5b79c21c887c0ec2efd7dfbbed5532effe78bcc3207"
)
_BRIDGE_DIRECT_AWARD_V14_QUALIFICATION_SHA256 = (
    "3f20e4bce811a988147701ca15999e5bc6624ca017f2845572f24a334cedad13"
)
_BRIDGE_DIRECT_AWARD_V15_QUALIFICATION_SHA256 = (
    "fb4a0c0279542e076badba7e6931ad7fbcddb76f176e421f0f027211102be46e"
)
_BRIDGE_DIRECT_AWARD_V16_QUALIFICATION_SHA256 = (
    "36b868868c469880179a36122f10a2a7642fc64452139eb3f4bbd2e0b18aa809"
)
_BRIDGE_DIRECT_AWARD_V17_QUALIFICATION_SHA256 = (
    "5dc39568270df8f41a2f02c5c2dfab4f63bcf4987bd34dd8fbadf225801fbb2a"
)
_BRIDGE_DIRECT_AWARD_V18_QUALIFICATION_SHA256 = (
    "8e215d5ee54d88826d146f0cd4cb618fec95d35cbeff276b0b1031141a40d827"
)
_BRIDGE_DIRECT_AWARD_V19_QUALIFICATION_SHA256 = (
    "162aa7d5ea4bef836eaa970e174ef1444939f61ed66e6d4c6ba89b1a04170896"
)
_BRIDGE_DIRECT_AWARD_V20_QUALIFICATION_SHA256 = (
    "76c1a78bc50a6f41df5dc7ad6b064319626748cd354b2c789eeec7543d6d2c64"
)
_BRIDGE_DIRECT_AWARD_V21_QUALIFICATION_SHA256 = (
    "fac88c220b943c1e3065ebc03f9fce3684393a7e04711d68d5561b591ee38507"
)
_BRIDGE_DIRECT_AWARD_V22_QUALIFICATION_SHA256 = (
    "018a7b0a14de39f283bd6e46afc8b9a840d07efbc55918c9f30dbec1c435df65"
)
_BRIDGE_DIRECT_AWARD_V23_QUALIFICATION_SHA256 = (
    "570f4b7bda4148bdddbd3a3de5c7cd56b459ecd82ccda1085c88d26ef747ca8f"
)
_BRIDGE_DIRECT_AWARD_V24_QUALIFICATION_SHA256 = (
    "0214545db4a1961b229a31527cd5bf4b49994ea2985eac61cd35f8a103df5cb2"
)
_BRIDGE_DIRECT_AWARD_V25_QUALIFICATION_SHA256 = (
    "ee04f9181f172d2be7e0ebdc2cd97ef427a50c4373109f921079cf89ea609fc9"
)
_BRIDGE_DIRECT_AWARD_V26_QUALIFICATION_SHA256 = (
    "66cfdd827baeb92e91c36cdbeb9f8c02035ba28c64799f9cfcd6afc9b049f69d"
)
_BRIDGE_DIRECT_AWARD_V27_QUALIFICATION_SHA256 = (
    "aa76996e041b18ff5585a2958e5936b51d5ba76d06f71a361278586f0602e63e"
)
_BRIDGE_DIRECT_AWARD_V28_QUALIFICATION_SHA256 = (
    "38798776d1d3bc7d19cada8f78d0cc304d25086f7bfe2671ac71d4cc639be559"
)
_BRIDGE_DIRECT_AWARD_V29_QUALIFICATION_SHA256 = (
    "fc4092084e720bd880b06066aef5106524019616c99263424106522c1dcf5c91"
)
_BRIDGE_DIRECT_AWARD_V30_QUALIFICATION_SHA256 = (
    "dbac3f52829fb8fb7dbed6ce55aafd8bb6d37a1ca4b1710c47aebd6730b0b3bf"
)
_BRIDGE_DIRECT_AWARD_V31_QUALIFICATION_SHA256 = (
    "78459a6486505404185929e848463a83e1497cb80eab0a16802e3979d4ba8b1d"
)
_BRIDGE_DIRECT_AWARD_V32_QUALIFICATION_SHA256 = (
    "4ce6f5a56680ac16bfe4a04c1f0e7aca953b2c0f3822230971d46633d2e683a3"
)
_BRIDGE_DIRECT_AWARD_V33_QUALIFICATION_SHA256 = (
    "0635c6a842825c3c2e64e451c37b23fcd95dee913e561b767f2875e26398d021"
)
_BRIDGE_DIRECT_AWARD_V34_QUALIFICATION_SHA256 = (
    "c2635d6c839d5649cc212b161b0a369b4a0a034664b6fd5f9c036e18f9cc36b4"
)
_BRIDGE_DIRECT_AWARD_V35_QUALIFICATION_SHA256 = (
    "b79febf796b03090200f8215317be5713d614607be8d3c304f82840bcd6fcb1a"
)
_BRIDGE_DIRECT_AWARD_V36_QUALIFICATION_SHA256 = (
    "ddffcd699fd2d72392665e4f99daced034a50c620531e1a7fd5eab8747dab5ca"
)
_BRIDGE_DIRECT_AWARD_V37_QUALIFICATION_SHA256 = (
    "fb8c9d8e1f7c528f100ff4f8b4f398743487734e10c4ba4a9f0a6fb73f6dfed4"
)
_BRIDGE_DIRECT_AWARD_V38_QUALIFICATION_SHA256 = (
    "2714efbc79011be26228c5cd47f8f4f6426be1feaa92cba3f1eb9153006eefb3"
)
_BRIDGE_DIRECT_AWARD_V39_QUALIFICATION_SHA256 = (
    "e1097d2ded33dcccf1d94de44287e175eddf1ef9ef8b228020613bfb8479a02b"
)
_BRIDGE_DIRECT_AWARD_V40_QUALIFICATION_SHA256 = (
    "c21f0cba48abb701120183ea216f71ae231e15627b8e5e85646d4c6c4e744d80"
)
_BRIDGE_DIRECT_AWARD_V41_QUALIFICATION_SHA256 = (
    "54109162894467c0b234af24bfd6d8b1d5aeaaf8f020cf7e2adbf7b7e9b436ca"
)
_BRIDGE_DIRECT_AWARD_V42_QUALIFICATION_SHA256 = (
    "55de5cf1715bdf6b5226cb2f6db4f036dd87761a8063b5e2c49942076314223f"
)
_BRIDGE_DIRECT_AWARD_V43_QUALIFICATION_SHA256 = (
    "97c07c6886a774457aecf18bb85ac13226f49965941d0fafce6721f1e112a58c"
)
_BRIDGE_DIRECT_AWARD_V44_QUALIFICATION_SHA256 = (
    "454df1f3845ed76a88d68c33a7ccb61bc8185c0466791d2a78995ca09c1ba830"
)
_BRIDGE_DIRECT_AWARD_V45_QUALIFICATION_SHA256 = (
    "af71f3e88e9561c22357e1cf790428948e42812c4c16f4318f8ad09b086bdeb7"
)
_BRIDGE_DIRECT_AWARD_V46_QUALIFICATION_SHA256 = (
    "84da8be5b9a04a84ffc8c47be98d74df62faae576181b26be5b815d1b6fd7c27"
)
_BRIDGE_DIRECT_AWARD_V47_QUALIFICATION_SHA256 = (
    "99c8a4fa6cdbbff67adaaa4837a593453dc83c46b50ff97eb2d1dc14ae8acdf2"
)
_BRIDGE_DIRECT_AWARD_V48_QUALIFICATION_SHA256 = (
    "c6f4dd7278767787b55f08912de442e07e7f3e7898e91264f0b752927e522b72"
)
_BRIDGE_DIRECT_AWARD_V49_QUALIFICATION_SHA256 = (
    "20eed79d5b1c635bce3a0dae81d308d3ccd9f75a01c669118e2a5a581a8d6cfe"
)
_BRIDGE_DIRECT_AWARD_V50_QUALIFICATION_SHA256 = (
    "df319f66301bbeab70408ee6206cca48f579ce6f2299c6e20c3f74df805da7b1"
)
_BRIDGE_DIRECT_AWARD_V51_QUALIFICATION_SHA256 = (
    "5443e778fc186479905d27a0300eeb815c9a301941d5b9bc05a37a88efef6b54"
)
_BRIDGE_DIRECT_AWARD_V52_QUALIFICATION_SHA256 = (
    "1978d26ab7214dc4ae60deea800424c47d6e05759fd709ee762d91cd2b32a4a2"
)
_BRIDGE_DIRECT_AWARD_V53_QUALIFICATION_SHA256 = (
    "99c07357334674f88edad40e3cbe3ab084d358c6ca40ac3b2a6e14be2202fc94"
)
_BRIDGE_DIRECT_AWARD_V54_QUALIFICATION_SHA256 = (
    "4e3ed9f6103479862a7a52f7cb0d8b3b1863a34a9661d39a5fb60b9ff29d82b8"
)
_BRIDGE_DIRECT_AWARD_V55_QUALIFICATION_SHA256 = (
    "c9921e6f368e5bb060a7ba75f6231442c0e30ba15129103b4e5936d88ecc06ea"
)
_BRIDGE_DIRECT_AWARD_V56_QUALIFICATION_SHA256 = (
    "f0e8cd4815cf0d9c56cffd6c1b2594076296fe04d1c5550629f0fde0db5e4064"
)
_BRIDGE_DIRECT_AWARD_V58_QUALIFICATION_SHA256 = (
    "a69e02ddb3c0b77fbe9af82c5e6629474e5034f1882c7e5d26a31026e21a668f"
)
_BRIDGE_DIRECT_AWARD_V59_QUALIFICATION_SHA256 = (
    "573d5887e9f589ccc4a48d812b20b545c88ad51230574a894c4038f4ee4bc643"
)
_BRIDGE_DIRECT_AWARD_V60_QUALIFICATION_SHA256 = (
    "c89d55a090785bca07fc26ddeaeeb0ff3d58817a589639414a8012ffc397afb3"
)
_BRIDGE_DIRECT_AWARD_V61_QUALIFICATION_SHA256 = (
    "78a4fd43c850d7b62c318a3920a5a00d4f994a5edf0186b1aedccdf1e760f32a"
)
_BRIDGE_DIRECT_AWARD_V62_QUALIFICATION_SHA256 = (
    "d5ad728ef9c1250de31239222d7011b0ae51a046a453ca475fd185b131aafe6d"
)
_BRIDGE_DIRECT_AWARD_V63_QUALIFICATION_SHA256 = (
    "0c50a56a3880e1fadcd4b532661d75d7689f46c8a45ede8346df4caf3a60f944"
)
_BRIDGE_DIRECT_AWARD_V64_QUALIFICATION_SHA256 = (
    "393519932268d82c5481e914c1daaba371a5f829d591ebace9c15f5df235c8b7"
)
_BRIDGE_DIRECT_AWARD_V66_QUALIFICATION_SHA256 = (
    "1ad8f744d519e8d4a00af93ecfbabaa04c3f1176bda4957d3093677c6cce0c88"
)
_BRIDGE_DIRECT_AWARD_V67_QUALIFICATION_SHA256 = (
    "34a632c43464b7fc2218718897c43da3548f4b29c61d3cb8fca890d554895422"
)
_BRIDGE_DIRECT_AWARD_V68_QUALIFICATION_SHA256 = (
    "27a3f26c33e6c3902ebf9680d77785ff5fad528a2f84511666d8c5b0e8f3565c"
)
_BRIDGE_DIRECT_AWARD_V69_QUALIFICATION_SHA256 = (
    "cd5f54f03bd3b149f75e5bca357890bb532f6ec644d9ff95e56557aaa389be0e"
)
_CLI_COMPOSITION_V70_QUALIFICATION_SHA256 = (
    "f299d129c7d7c9abfc972079d63e5c43045f6310f1aac56f737976c9959f4073"
)
_SOURCE_ERROR_V71_QUALIFICATION_SHA256 = (
    "93da4f89e174aa1e99c3736a8c907ce0f01b09827c443398aae37a504c0f7cc3"
)
_QUARTERLY_ACCOUNTING_V72_QUALIFICATION_SHA256 = (
    "ffd0484e6f4d48c85c7041f5080cdd8eeb83a348559700f1de570aa8177e3fd5"
)
_METADATA_BUDGET_V73_QUALIFICATION_SHA256 = (
    "89f32735696f6584f50d1e482dd051b715df012f0317b598312a961775e7eb60"
)
_MAPPING_COMPUTATION_V74_QUALIFICATION_SHA256 = (
    "06c018739079d114a7fd882849b58c987d987502d92d3df52a4b4f115130cb02"
)
_MAPPING_EVIDENCE_V75_QUALIFICATION_SHA256 = (
    "5a382a4e7c8b575433faa5d8345af7ec1e316ff8d5ba49920756005ce7e96c76"
)
_PARSER_OUTPUT_V76_QUALIFICATION_SHA256 = (
    "185e911243c7b3e3757e0a2bf7a0bf766abebc0cf129f6f06c27a4865bbf9a24"
)
_CLEAN_CAPABILITY_CUTOVER_V77_QUALIFICATION_SHA256 = (
    "25e89c3b0fc6785f67b83a1d8b317f4ef93ca3167e1c14cc8e219592a175e99f"
)
_CLEAN_SYMBOL_CUTOVER_V78_QUALIFICATION_SHA256 = (
    "8eab443b84ab6eebe2cef625b88a1bd4709dff1aaf2ceab4c1ad60c584e60fb0"
)
_CLEAN_SYMBOL_CUTOVER_V78_CHANGED_SOURCES = frozenset(
    {
        "arelle_parser.py",
        "automatic_data_release.py",
        "automatic_mapping.py",
        "automatic_mapping_disclosures.py",
        "automatic_mapping_runner.py",
        "automatic_source_mapping.py",
        "award_disclosure_mapping.py",
        "common_stock_mapping.py",
        "composite_debt_mapping.py",
        "current_debt_mapping.py",
        "equity_coverage.py",
        "facts.py",
        "ingestion.py",
        "issuer_classification.py",
        "issuer_identity.py",
        "issuer_release_evidence.py",
        "lease_liability_mapping.py",
        "mapping_input_identity.py",
        "mapping_input_storage.py",
        "metadata.py",
        "original_preparation.py",
        "parser_action_evidence.py",
        "parser_action_identity.py",
        "parser_actions.py",
        "preparation_runner.py",
        "primary_statement_scope.py",
        "q3_asset_perimeter_mapping.py",
        "q3_lease_mapping.py",
        "quarterly_capital_fact_set.py",
        "quarterly_mapping.py",
        "registered_accrued_operating_liabilities.py",
        "registered_capital_expenditure.py",
        "registered_depreciation.py",
        "registered_investment_assets.py",
        "registered_liability_residuals.py",
        "registered_noncontrolling_equity.py",
        "registered_revenue.py",
        "registered_statement_rows.py",
        "regulatory_validation.py",
        "replay.py",
        "sec_capture.py",
        "sec_classification_source.py",
        "sec_integrity.py",
        "sec_jurisdiction_source.py",
        "sec_rebuild.py",
        "sec_source.py",
        "snapshots.py",
        "source_acquisition.py",
        "standard_accounting_representations.py",
        "statement_cash.py",
        "statement_cash_membership.py",
        "statement_equity.py",
        "statement_issuer_scope.py",
    }
)
_CLEAN_SYMBOL_CUTOVER_V79_QUALIFICATION_SHA256 = (
    "5ef0dbfc8b31008ba72b8f68404134735939b00eeb71f4ac39361f572e8b476c"
)
_CLEAN_SYMBOL_CUTOVER_V79_CHANGED_SOURCES = frozenset(
    {
        "automatic_mapping.py",
        "automatic_mapping_batch.py",
        "automatic_mapping_runner.py",
        "quarterly_capital_fact_set.py",
        "quarterly_mapping.py",
    }
)
_CLEAN_SYMBOL_CUTOVER_V80_QUALIFICATION_SHA256 = (
    "7ab1e4c3a2fc58dffb54b95a8a1bb29d19c26196397952a899a99b65810c665f"
)
_CLEAN_SYMBOL_CUTOVER_V80_CHANGED_SOURCES = frozenset(
    {
        "app.py",
        "automatic_data_release.py",
        "automatic_mapping.py",
        "equity_award_evidence.py",
        "facts.py",
        "metadata.py",
        "quarterly_mapping.py",
        "source_acquisition.py",
    }
)
_APPROVED = object()


class RetainedAnnualMappingCertificateV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol: Literal["retained-annual-mapping-certificate.v1"]
    approval_id: Literal["issue556-annual31b-v1"]
    source_revision: Literal["31b2483d064e5aee8b3ea6bc79e391eeec6ae7a5"]
    manifest_digests: tuple[str, ...]
    profile_digest: str
    original_protocol: Literal["original-issuer-operating-v2"]
    mapping_version: Literal["annual-statements-v1"]
    original_policy: dict[str, JsonValue]
    original_policy_digest: str
    executing_sources: dict[str, str]
    executing_closure_digest: str


class RetainedAnnualExecutionQualificationV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol: Literal["retained-annual-execution-qualification.v1"]
    qualification_id: Literal[
        "issue602-original31b-execution-v1",
        "issue613-original31b-execution-v1",
        "issue612-original31b-execution-v1",
        "issue622-original31b-execution-v1",
        "issue621-original31b-execution-v1",
        "issue639-original31b-execution-v1",
        "issue632-original31b-execution-v1",
        "issue662-original31b-execution-v1",
        "issue500-original31b-execution-v1",
        "issue500-original31b-execution-v2",
        "issue500-original31b-execution-v3",
        "issue500-original31b-execution-v4",
        "issue500-original31b-execution-v5",
        "issue500-original31b-execution-v6",
        "issue500-original31b-execution-v7",
        "issue500-original31b-execution-v8",
        "issue500-original31b-execution-v9",
        "issue500-original31b-execution-v10",
        "issue500-original31b-execution-v11",
        "issue500-original31b-execution-v12",
        "issue500-original31b-execution-v13",
        "issue500-original31b-execution-v14",
        "issue500-original31b-execution-v15",
        "issue500-original31b-execution-v16",
        "issue500-original31b-execution-v17",
        "issue500-original31b-execution-v18",
        "issue500-original31b-execution-v19",
        "issue500-original31b-execution-v20",
        "issue500-original31b-execution-v21",
        "issue500-original31b-execution-v22",
        "issue500-original31b-execution-v23",
        "issue500-original31b-execution-v24",
        "issue500-original31b-execution-v25",
        "issue500-original31b-execution-v26",
        "issue500-original31b-execution-v27",
        "issue500-original31b-execution-v28",
        "issue500-original31b-execution-v29",
        "issue500-original31b-execution-v30",
        "issue500-original31b-execution-v31",
        "issue500-original31b-execution-v32",
        "issue500-original31b-execution-v33",
        "issue500-original31b-execution-v34",
        "issue500-original31b-execution-v35",
        "issue500-original31b-execution-v36",
        "issue500-original31b-execution-v37",
        "issue500-original31b-execution-v38",
        "issue500-original31b-execution-v39",
        "issue500-original31b-execution-v40",
        "issue500-original31b-execution-v41",
        "issue500-original31b-execution-v42",
        "issue500-original31b-execution-v43",
        "issue500-original31b-execution-v44",
        "issue500-original31b-execution-v45",
        "issue500-original31b-execution-v46",
        "issue500-original31b-execution-v47",
        "issue500-original31b-execution-v48",
        "issue500-original31b-execution-v49",
        "issue500-original31b-execution-v50",
        "issue500-original31b-execution-v51",
        "issue500-original31b-execution-v52",
        "issue500-original31b-execution-v53",
        "issue500-original31b-execution-v54",
        "issue500-original31b-execution-v55",
        "issue500-original31b-execution-v56",
        "issue500-original31b-execution-v58",
        "issue500-original31b-execution-v59",
        "issue500-original31b-execution-v60",
        "issue500-original31b-execution-v61",
        "issue500-original31b-execution-v62",
        "issue500-original31b-execution-v63",
        "issue500-original31b-execution-v64",
        "issue500-original31b-execution-v66",
        "issue500-original31b-execution-v67",
        "issue500-original31b-execution-v68",
        "issue500-original31b-execution-v69",
        "issue500-original31b-execution-v70",
        "issue500-original31b-execution-v71",
        "issue500-original31b-execution-v72",
        "issue500-original31b-execution-v73",
        "issue500-original31b-execution-v74",
        "issue500-original31b-execution-v75",
        "issue500-original31b-execution-v76",
        "issue500-original31b-execution-v77",
        "issue500-original31b-execution-v78",
        "issue500-original31b-execution-v79",
        "issue500-original31b-execution-v80",
    ]
    original_certificate_sha256: str
    executing_sources: dict[str, str]
    executing_closure_digest: str
    qualification_input_digest: str
    qualification_output_digest: str


def _unavailable() -> DataReleaseError:
    return DataReleaseError(
        "RETAINED_ANNUAL_MAPPING_POLICY_UNAVAILABLE",
        "retained annual mapping policy is not approved for this deployment",
    )


class RetainedAnnualMappingPolicy:
    def __init__(
        self,
        certificate: RetainedAnnualMappingCertificateV1,
        *,
        approval: object,
        executing_sources: dict[str, str] | None = None,
    ) -> None:
        if approval is not _APPROVED:
            raise _unavailable()
        self._certificate = certificate
        self._executing_sources = executing_sources or certificate.executing_sources

    def require_context(
        self,
        *,
        policy_digest: str,
        source_revision: str,
        manifest_digest: str,
        profile: StatementProfileV1,
        mapping_version: str,
    ) -> None:
        certificate = self._certificate
        if (
            policy_digest != certificate.original_policy_digest
            or source_revision != certificate.source_revision
            or manifest_digest not in certificate.manifest_digests
            or profile.digest != certificate.profile_digest
            or mapping_version != certificate.mapping_version
        ):
            raise _unavailable()

    def _require_current(self) -> None:
        root = Path(__file__).parent
        for name, digest in self._executing_sources.items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
                raise _unavailable()

    def finish(self) -> None:
        self._require_current()

    @property
    def policy_digest(self) -> str:
        return self._certificate.original_policy_digest

    def evaluate(
        self,
        request: AutomaticMappingRequestV1,
        *,
        contents: dict[str, bytes],
        evidence_checks: AutomaticMappingEvidenceChecks,
    ) -> AutomaticMappingDecisionV1:
        if (
            request.source_revision != self._certificate.source_revision
            or request.proposal.mapping_version != self._certificate.mapping_version
            or request.original.policy_version != self._certificate.original_protocol
        ):
            raise _unavailable()
        action_refs = [
            ref
            for ref in request.evidence_refs
            if ref.role.startswith("sec-parser-action-")
        ]
        if not action_refs or any(
            ref.role
            not in {"sec-parser-action-report-v1", "sec-parser-action-result-v1"}
            for ref in action_refs
        ):
            raise _unavailable()
        for ref in action_refs:
            raw = contents.get(ref.content_hash)
            if raw is None or hashlib.sha256(raw).hexdigest() != ref.content_hash:
                raise _unavailable()
            if ref.role == "sec-parser-action-result-v1":
                from .parser_action_contracts import (
                    ParserActionInputV1,
                    ParserActionResultV1,
                )

                action = ParserActionResultV1.model_validate_json(raw)
                if type(action.request) is not ParserActionInputV1:
                    raise _unavailable()
        result = _evaluate_automatic_mapping(
            request,
            contents=contents,
            evidence_checks=evidence_checks,
            policy=_MappingPolicyIdentity(
                self.policy_digest, version="source-bound-us-gaap-v45"
            ),
        )
        return result


def retained_annual_mapping_policy() -> RetainedAnnualMappingPolicy:
    path = Path(__file__).parent / "resources/retained-annual-mapping-31b.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _CERTIFICATE_SHA256:
        raise _unavailable()
    certificate = RetainedAnnualMappingCertificateV1.model_validate_json(raw)
    if (
        sha256_digest(certificate.original_policy) != certificate.original_policy_digest
        or certificate.original_policy_digest
        != "0889a4c5a45d7215fb8650a2301f1bdfba803bb15456a0f0c59bbe03b0d94bd4"
        or sha256_digest(certificate.executing_sources)
        != certificate.executing_closure_digest
    ):
        raise _unavailable()
    execution_path = path.with_name("retained-annual-mapping-31b-execution-602.json")
    prior_raw = execution_path.read_bytes()
    if hashlib.sha256(prior_raw).hexdigest() != _PRIOR_EXECUTION_QUALIFICATION_SHA256:
        raise _unavailable()
    prior = RetainedAnnualExecutionQualificationV1.model_validate_json(prior_raw)
    previous_raw = path.with_name(
        "retained-annual-mapping-31b-execution-613.json"
    ).read_bytes()
    if (
        hashlib.sha256(previous_raw).hexdigest()
        != _PREVIOUS_EXECUTION_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    previous = RetainedAnnualExecutionQualificationV1.model_validate_json(previous_raw)
    execution_raw = path.with_name(
        "retained-annual-mapping-31b-execution-612.json"
    ).read_bytes()
    if hashlib.sha256(execution_raw).hexdigest() != _EXECUTION_QUALIFICATION_SHA256:
        raise _unavailable()
    execution = RetainedAnnualExecutionQualificationV1.model_validate_json(
        execution_raw
    )
    if (
        execution.original_certificate_sha256 != _CERTIFICATE_SHA256
        or previous.original_certificate_sha256 != _CERTIFICATE_SHA256
        or prior.original_certificate_sha256 != _CERTIFICATE_SHA256
        or prior.qualification_id != "issue602-original31b-execution-v1"
        or previous.qualification_id != "issue613-original31b-execution-v1"
        or execution.qualification_id != "issue612-original31b-execution-v1"
        or not set(previous.executing_sources) <= set(execution.executing_sources)
        or not set(prior.executing_sources) <= set(execution.executing_sources)
        or not set(certificate.executing_sources) <= set(execution.executing_sources)
        or sha256_digest(execution.executing_sources)
        != execution.executing_closure_digest
    ):
        raise _unavailable()
    direct_raw = path.with_name(
        "retained-annual-mapping-31b-execution-622.json"
    ).read_bytes()
    if hashlib.sha256(direct_raw).hexdigest() != _DIRECT_REVENUE_QUALIFICATION_SHA256:
        raise _unavailable()
    direct = RetainedAnnualExecutionQualificationV1.model_validate_json(direct_raw)
    if (
        direct.original_certificate_sha256 != _CERTIFICATE_SHA256
        or direct.qualification_id != "issue622-original31b-execution-v1"
        or not set(execution.executing_sources) <= set(direct.executing_sources)
        or sha256_digest(direct.executing_sources) != direct.executing_closure_digest
    ):
        raise _unavailable()
    jurisdiction_raw = path.with_name(
        "retained-annual-mapping-31b-execution-621.json"
    ).read_bytes()
    if (
        hashlib.sha256(jurisdiction_raw).hexdigest()
        != _ORIGINAL_JURISDICTION_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    jurisdiction = RetainedAnnualExecutionQualificationV1.model_validate_json(
        jurisdiction_raw
    )
    if (
        jurisdiction.original_certificate_sha256 != _CERTIFICATE_SHA256
        or jurisdiction.qualification_id != "issue621-original31b-execution-v1"
        or not set(direct.executing_sources) <= set(jurisdiction.executing_sources)
        or sha256_digest(jurisdiction.executing_sources)
        != jurisdiction.executing_closure_digest
    ):
        raise _unavailable()
    continuation_raw = path.with_name(
        "retained-annual-mapping-31b-execution-639.json"
    ).read_bytes()
    if (
        hashlib.sha256(continuation_raw).hexdigest()
        != _CASH_CONTINUATION_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    continuation = RetainedAnnualExecutionQualificationV1.model_validate_json(
        continuation_raw
    )
    if (
        continuation.original_certificate_sha256 != _CERTIFICATE_SHA256
        or continuation.qualification_id != "issue639-original31b-execution-v1"
        or not set(jurisdiction.executing_sources)
        <= set(continuation.executing_sources)
        or sha256_digest(continuation.executing_sources)
        != continuation.executing_closure_digest
    ):
        raise _unavailable()
    primary_path = path.with_name("retained-annual-mapping-31b-execution-632.json")
    primary_raw = primary_path.read_bytes()
    if (
        hashlib.sha256(primary_raw).hexdigest()
        != _PRIMARY_STATEMENT_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    primary = RetainedAnnualExecutionQualificationV1.model_validate_json(primary_raw)
    if (
        primary.original_certificate_sha256 != _CERTIFICATE_SHA256
        or primary.qualification_id != "issue632-original31b-execution-v1"
        or not set(continuation.executing_sources) <= set(primary.executing_sources)
        or sha256_digest(primary.executing_sources) != primary.executing_closure_digest
    ):
        raise _unavailable()
    typed_dimension_path = path.with_name(
        "retained-annual-mapping-31b-execution-662.json"
    )
    typed_dimension_raw = typed_dimension_path.read_bytes()
    if (
        hashlib.sha256(typed_dimension_raw).hexdigest()
        != _TYPED_DIMENSION_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    typed_dimension = RetainedAnnualExecutionQualificationV1.model_validate_json(
        typed_dimension_raw
    )
    if (
        typed_dimension.original_certificate_sha256 != _CERTIFICATE_SHA256
        or typed_dimension.qualification_id != "issue662-original31b-execution-v1"
        or not set(primary.executing_sources) <= set(typed_dimension.executing_sources)
        or sha256_digest(typed_dimension.executing_sources)
        != typed_dimension.executing_closure_digest
    ):
        raise _unavailable()
    bridge_readiness_raw = path.with_name(
        "retained-annual-mapping-31b-execution-500.json"
    ).read_bytes()
    if (
        hashlib.sha256(bridge_readiness_raw).hexdigest()
        != _BRIDGE_READINESS_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    bridge_readiness = RetainedAnnualExecutionQualificationV1.model_validate_json(
        bridge_readiness_raw
    )
    if (
        bridge_readiness.original_certificate_sha256 != _CERTIFICATE_SHA256
        or bridge_readiness.qualification_id != "issue500-original31b-execution-v1"
        or not set(typed_dimension.executing_sources)
        <= set(bridge_readiness.executing_sources)
        or sha256_digest(bridge_readiness.executing_sources)
        != bridge_readiness.executing_closure_digest
    ):
        raise _unavailable()
    successor_path = path.with_name("retained-annual-mapping-31b-execution-500-v2.json")
    successor_raw = successor_path.read_bytes()
    if (
        hashlib.sha256(successor_raw).hexdigest()
        != _BRIDGE_SUCCESSOR_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    successor = RetainedAnnualExecutionQualificationV1.model_validate_json(
        successor_raw
    )
    if (
        successor.original_certificate_sha256 != _CERTIFICATE_SHA256
        or successor.qualification_id != "issue500-original31b-execution-v2"
        or not set(bridge_readiness.executing_sources)
        <= set(successor.executing_sources)
        or sha256_digest(successor.executing_sources)
        != successor.executing_closure_digest
    ):
        raise _unavailable()
    final_path = path.with_name("retained-annual-mapping-31b-execution-500-v3.json")
    final_raw = final_path.read_bytes()
    if hashlib.sha256(final_raw).hexdigest() != _BRIDGE_FINAL_QUALIFICATION_SHA256:
        raise _unavailable()
    final = RetainedAnnualExecutionQualificationV1.model_validate_json(final_raw)
    if (
        final.original_certificate_sha256 != _CERTIFICATE_SHA256
        or final.qualification_id != "issue500-original31b-execution-v3"
        or not set(successor.executing_sources) <= set(final.executing_sources)
        or sha256_digest(final.executing_sources) != final.executing_closure_digest
    ):
        raise _unavailable()
    automatic_coverage_path = path.with_name(
        "retained-annual-mapping-31b-execution-500-v4.json"
    )
    automatic_coverage_raw = automatic_coverage_path.read_bytes()
    if (
        not _BRIDGE_AUTOMATIC_COVERAGE_QUALIFICATION_SHA256
        or hashlib.sha256(automatic_coverage_raw).hexdigest()
        != _BRIDGE_AUTOMATIC_COVERAGE_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    automatic_coverage = RetainedAnnualExecutionQualificationV1.model_validate_json(
        automatic_coverage_raw
    )
    if (
        automatic_coverage.original_certificate_sha256 != _CERTIFICATE_SHA256
        or automatic_coverage.qualification_id != "issue500-original31b-execution-v4"
        or not set(final.executing_sources) <= set(automatic_coverage.executing_sources)
        or sha256_digest(automatic_coverage.executing_sources)
        != automatic_coverage.executing_closure_digest
    ):
        raise _unavailable()
    reviewed_path = path.with_name("retained-annual-mapping-31b-execution-500-v5.json")
    reviewed_raw = reviewed_path.read_bytes()
    if (
        hashlib.sha256(reviewed_raw).hexdigest()
        != _BRIDGE_COVERAGE_REVIEW_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    reviewed = RetainedAnnualExecutionQualificationV1.model_validate_json(reviewed_raw)
    if (
        reviewed.original_certificate_sha256 != _CERTIFICATE_SHA256
        or reviewed.qualification_id != "issue500-original31b-execution-v5"
        or not set(automatic_coverage.executing_sources)
        <= set(reviewed.executing_sources)
        or sha256_digest(reviewed.executing_sources)
        != reviewed.executing_closure_digest
    ):
        raise _unavailable()
    direct_award_path = path.with_name(
        "retained-annual-mapping-31b-execution-500-v9.json"
    )
    direct_award_raw = direct_award_path.read_bytes()
    if (
        hashlib.sha256(direct_award_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    direct_award = RetainedAnnualExecutionQualificationV1.model_validate_json(
        direct_award_raw
    )
    if (
        direct_award.original_certificate_sha256 != _CERTIFICATE_SHA256
        or direct_award.qualification_id != "issue500-original31b-execution-v9"
        or not set(reviewed.executing_sources) <= set(direct_award.executing_sources)
        or sha256_digest(direct_award.executing_sources)
        != direct_award.executing_closure_digest
    ):
        raise _unavailable()
    successor_path = path.with_name(
        "retained-annual-mapping-31b-execution-500-v10.json"
    )
    successor_raw = successor_path.read_bytes()
    if (
        hashlib.sha256(successor_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V10_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    successor = RetainedAnnualExecutionQualificationV1.model_validate_json(
        successor_raw
    )
    if (
        successor.original_certificate_sha256 != _CERTIFICATE_SHA256
        or successor.qualification_id != "issue500-original31b-execution-v10"
        or not set(direct_award.executing_sources) <= set(successor.executing_sources)
        or sha256_digest(successor.executing_sources)
        != successor.executing_closure_digest
    ):
        raise _unavailable()
    v11_path = path.with_name("retained-annual-mapping-31b-execution-500-v11.json")
    v11_raw = v11_path.read_bytes()
    if (
        hashlib.sha256(v11_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V11_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v11 = RetainedAnnualExecutionQualificationV1.model_validate_json(v11_raw)
    if (
        v11.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v11.qualification_id != "issue500-original31b-execution-v11"
        or not set(successor.executing_sources) <= set(v11.executing_sources)
        or sha256_digest(v11.executing_sources) != v11.executing_closure_digest
    ):
        raise _unavailable()
    v12_path = path.with_name("retained-annual-mapping-31b-execution-500-v12.json")
    v12_raw = v12_path.read_bytes()
    if (
        hashlib.sha256(v12_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V12_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v12 = RetainedAnnualExecutionQualificationV1.model_validate_json(v12_raw)
    if (
        v12.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v12.qualification_id != "issue500-original31b-execution-v12"
        or not set(v11.executing_sources) <= set(v12.executing_sources)
        or sha256_digest(v12.executing_sources) != v12.executing_closure_digest
    ):
        raise _unavailable()
    v13_path = path.with_name("retained-annual-mapping-31b-execution-500-v13.json")
    v13_raw = v13_path.read_bytes()
    if (
        hashlib.sha256(v13_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V13_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v13 = RetainedAnnualExecutionQualificationV1.model_validate_json(v13_raw)
    if (
        v13.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v13.qualification_id != "issue500-original31b-execution-v13"
        or not set(v12.executing_sources) <= set(v13.executing_sources)
        or sha256_digest(v13.executing_sources) != v13.executing_closure_digest
    ):
        raise _unavailable()
    v14_path = path.with_name("retained-annual-mapping-31b-execution-500-v14.json")
    v14_raw = v14_path.read_bytes()
    if (
        hashlib.sha256(v14_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V14_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v14 = RetainedAnnualExecutionQualificationV1.model_validate_json(v14_raw)
    if (
        v14.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v14.qualification_id != "issue500-original31b-execution-v14"
        or not set(v13.executing_sources) <= set(v14.executing_sources)
        or sha256_digest(v14.executing_sources) != v14.executing_closure_digest
    ):
        raise _unavailable()
    v15_path = path.with_name("retained-annual-mapping-31b-execution-500-v15.json")
    v15_raw = v15_path.read_bytes()
    if (
        hashlib.sha256(v15_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V15_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v15 = RetainedAnnualExecutionQualificationV1.model_validate_json(v15_raw)
    if (
        v15.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v15.qualification_id != "issue500-original31b-execution-v15"
        or not set(v14.executing_sources) <= set(v15.executing_sources)
        or sha256_digest(v15.executing_sources) != v15.executing_closure_digest
    ):
        raise _unavailable()
    v16_path = path.with_name("retained-annual-mapping-31b-execution-500-v16.json")
    v16_raw = v16_path.read_bytes()
    if (
        hashlib.sha256(v16_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V16_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v16 = RetainedAnnualExecutionQualificationV1.model_validate_json(v16_raw)
    if (
        v16.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v16.qualification_id != "issue500-original31b-execution-v16"
        or not set(v15.executing_sources) <= set(v16.executing_sources)
        or sha256_digest(v16.executing_sources) != v16.executing_closure_digest
    ):
        raise _unavailable()
    v17_path = path.with_name("retained-annual-mapping-31b-execution-500-v17.json")
    v17_raw = v17_path.read_bytes()
    if (
        hashlib.sha256(v17_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V17_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v17 = RetainedAnnualExecutionQualificationV1.model_validate_json(v17_raw)
    if (
        v17.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v17.qualification_id != "issue500-original31b-execution-v17"
        or not set(v16.executing_sources) <= set(v17.executing_sources)
        or sha256_digest(v17.executing_sources) != v17.executing_closure_digest
    ):
        raise _unavailable()
    v18_path = path.with_name("retained-annual-mapping-31b-execution-500-v18.json")
    v18_raw = v18_path.read_bytes()
    if (
        hashlib.sha256(v18_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V18_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v18 = RetainedAnnualExecutionQualificationV1.model_validate_json(v18_raw)
    if (
        v18.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v18.qualification_id != "issue500-original31b-execution-v18"
        or not set(v17.executing_sources) <= set(v18.executing_sources)
        or sha256_digest(v18.executing_sources) != v18.executing_closure_digest
    ):
        raise _unavailable()
    v19_path = path.with_name("retained-annual-mapping-31b-execution-500-v19.json")
    v19_raw = v19_path.read_bytes()
    if (
        hashlib.sha256(v19_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V19_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v19 = RetainedAnnualExecutionQualificationV1.model_validate_json(v19_raw)
    if (
        v19.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v19.qualification_id != "issue500-original31b-execution-v19"
        or not set(v18.executing_sources) <= set(v19.executing_sources)
        or sha256_digest(v19.executing_sources) != v19.executing_closure_digest
    ):
        raise _unavailable()
    v20_path = path.with_name("retained-annual-mapping-31b-execution-500-v20.json")
    v20_raw = v20_path.read_bytes()
    if (
        hashlib.sha256(v20_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V20_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v20 = RetainedAnnualExecutionQualificationV1.model_validate_json(v20_raw)
    if (
        v20.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v20.qualification_id != "issue500-original31b-execution-v20"
        or not set(v19.executing_sources) <= set(v20.executing_sources)
        or sha256_digest(v20.executing_sources) != v20.executing_closure_digest
    ):
        raise _unavailable()
    v21_path = path.with_name("retained-annual-mapping-31b-execution-500-v21.json")
    v21_raw = v21_path.read_bytes()
    if (
        hashlib.sha256(v21_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V21_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v21 = RetainedAnnualExecutionQualificationV1.model_validate_json(v21_raw)
    if (
        v21.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v21.qualification_id != "issue500-original31b-execution-v21"
        or not set(v20.executing_sources) <= set(v21.executing_sources)
        or sha256_digest(v21.executing_sources) != v21.executing_closure_digest
    ):
        raise _unavailable()
    v22_path = path.with_name("retained-annual-mapping-31b-execution-500-v22.json")
    v22_raw = v22_path.read_bytes()
    if (
        hashlib.sha256(v22_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V22_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v22 = RetainedAnnualExecutionQualificationV1.model_validate_json(v22_raw)
    if (
        v22.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v22.qualification_id != "issue500-original31b-execution-v22"
        or not set(v21.executing_sources) <= set(v22.executing_sources)
        or sha256_digest(v22.executing_sources) != v22.executing_closure_digest
    ):
        raise _unavailable()
    v23_path = path.with_name("retained-annual-mapping-31b-execution-500-v23.json")
    v23_raw = v23_path.read_bytes()
    if (
        hashlib.sha256(v23_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V23_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v23 = RetainedAnnualExecutionQualificationV1.model_validate_json(v23_raw)
    if (
        v23.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v23.qualification_id != "issue500-original31b-execution-v23"
        or not set(v22.executing_sources) <= set(v23.executing_sources)
        or sha256_digest(v23.executing_sources) != v23.executing_closure_digest
    ):
        raise _unavailable()
    v24_path = path.with_name("retained-annual-mapping-31b-execution-500-v24.json")
    v24_raw = v24_path.read_bytes()
    if (
        hashlib.sha256(v24_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V24_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v24 = RetainedAnnualExecutionQualificationV1.model_validate_json(v24_raw)
    if (
        v24.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v24.qualification_id != "issue500-original31b-execution-v24"
        or not set(v23.executing_sources) <= set(v24.executing_sources)
        or sha256_digest(v24.executing_sources) != v24.executing_closure_digest
    ):
        raise _unavailable()
    v25_path = path.with_name("retained-annual-mapping-31b-execution-500-v25.json")
    v25_raw = v25_path.read_bytes()
    if (
        hashlib.sha256(v25_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V25_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v25 = RetainedAnnualExecutionQualificationV1.model_validate_json(v25_raw)
    if (
        v25.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v25.qualification_id != "issue500-original31b-execution-v25"
        or not set(v24.executing_sources) <= set(v25.executing_sources)
        or sha256_digest(v25.executing_sources) != v25.executing_closure_digest
    ):
        raise _unavailable()
    v26_path = path.with_name("retained-annual-mapping-31b-execution-500-v26.json")
    v26_raw = v26_path.read_bytes()
    if (
        hashlib.sha256(v26_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V26_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v26 = RetainedAnnualExecutionQualificationV1.model_validate_json(v26_raw)
    if (
        v26.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v26.qualification_id != "issue500-original31b-execution-v26"
        or not set(v25.executing_sources) <= set(v26.executing_sources)
        or sha256_digest(v26.executing_sources) != v26.executing_closure_digest
    ):
        raise _unavailable()
    v27_path = path.with_name("retained-annual-mapping-31b-execution-500-v27.json")
    v27_raw = v27_path.read_bytes()
    if (
        hashlib.sha256(v27_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V27_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v27 = RetainedAnnualExecutionQualificationV1.model_validate_json(v27_raw)
    if (
        v27.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v27.qualification_id != "issue500-original31b-execution-v27"
        or not set(v26.executing_sources) <= set(v27.executing_sources)
        or sha256_digest(v27.executing_sources) != v27.executing_closure_digest
    ):
        raise _unavailable()
    v28_path = path.with_name("retained-annual-mapping-31b-execution-500-v28.json")
    v28_raw = v28_path.read_bytes()
    if (
        hashlib.sha256(v28_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V28_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v28 = RetainedAnnualExecutionQualificationV1.model_validate_json(v28_raw)
    if (
        v28.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v28.qualification_id != "issue500-original31b-execution-v28"
        or not set(v27.executing_sources) <= set(v28.executing_sources)
        or sha256_digest(v28.executing_sources) != v28.executing_closure_digest
    ):
        raise _unavailable()
    v29_path = path.with_name("retained-annual-mapping-31b-execution-500-v29.json")
    v29_raw = v29_path.read_bytes()
    if (
        hashlib.sha256(v29_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V29_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v29 = RetainedAnnualExecutionQualificationV1.model_validate_json(v29_raw)
    if (
        v29.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v29.qualification_id != "issue500-original31b-execution-v29"
        or not set(v28.executing_sources) <= set(v29.executing_sources)
        or sha256_digest(v29.executing_sources) != v29.executing_closure_digest
    ):
        raise _unavailable()
    v30_path = path.with_name("retained-annual-mapping-31b-execution-500-v30.json")
    v30_raw = v30_path.read_bytes()
    if (
        hashlib.sha256(v30_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V30_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v30 = RetainedAnnualExecutionQualificationV1.model_validate_json(v30_raw)
    if (
        v30.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v30.qualification_id != "issue500-original31b-execution-v30"
        or not set(v29.executing_sources) <= set(v30.executing_sources)
        or sha256_digest(v30.executing_sources) != v30.executing_closure_digest
    ):
        raise _unavailable()
    v31_path = path.with_name("retained-annual-mapping-31b-execution-500-v31.json")
    v31_raw = v31_path.read_bytes()
    if (
        hashlib.sha256(v31_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V31_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v31 = RetainedAnnualExecutionQualificationV1.model_validate_json(v31_raw)
    if (
        v31.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v31.qualification_id != "issue500-original31b-execution-v31"
        or not set(v30.executing_sources) <= set(v31.executing_sources)
        or sha256_digest(v31.executing_sources) != v31.executing_closure_digest
    ):
        raise _unavailable()
    v32_path = path.with_name("retained-annual-mapping-31b-execution-500-v32.json")
    v32_raw = v32_path.read_bytes()
    if (
        hashlib.sha256(v32_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V32_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v32 = RetainedAnnualExecutionQualificationV1.model_validate_json(v32_raw)
    if (
        v32.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v32.qualification_id != "issue500-original31b-execution-v32"
        or not set(v31.executing_sources) <= set(v32.executing_sources)
        or sha256_digest(v32.executing_sources) != v32.executing_closure_digest
    ):
        raise _unavailable()
    v33_path = path.with_name("retained-annual-mapping-31b-execution-500-v33.json")
    v33_raw = v33_path.read_bytes()
    if (
        hashlib.sha256(v33_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V33_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v33 = RetainedAnnualExecutionQualificationV1.model_validate_json(v33_raw)
    if (
        v33.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v33.qualification_id != "issue500-original31b-execution-v33"
        or not set(v32.executing_sources) <= set(v33.executing_sources)
        or sha256_digest(v33.executing_sources) != v33.executing_closure_digest
    ):
        raise _unavailable()
    v34_path = path.with_name("retained-annual-mapping-31b-execution-500-v34.json")
    v34_raw = v34_path.read_bytes()
    if (
        hashlib.sha256(v34_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V34_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v34 = RetainedAnnualExecutionQualificationV1.model_validate_json(v34_raw)
    if (
        v34.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v34.qualification_id != "issue500-original31b-execution-v34"
        or not set(v33.executing_sources) <= set(v34.executing_sources)
        or sha256_digest(v34.executing_sources) != v34.executing_closure_digest
    ):
        raise _unavailable()
    v35_path = path.with_name("retained-annual-mapping-31b-execution-500-v35.json")
    v35_raw = v35_path.read_bytes()
    if (
        hashlib.sha256(v35_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V35_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v35 = RetainedAnnualExecutionQualificationV1.model_validate_json(v35_raw)
    if (
        v35.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v35.qualification_id != "issue500-original31b-execution-v35"
        or not set(v34.executing_sources) <= set(v35.executing_sources)
        or sha256_digest(v35.executing_sources) != v35.executing_closure_digest
    ):
        raise _unavailable()
    v36_path = path.with_name("retained-annual-mapping-31b-execution-500-v36.json")
    v36_raw = v36_path.read_bytes()
    if (
        hashlib.sha256(v36_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V36_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v36 = RetainedAnnualExecutionQualificationV1.model_validate_json(v36_raw)
    if (
        v36.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v36.qualification_id != "issue500-original31b-execution-v36"
        or not set(v35.executing_sources) <= set(v36.executing_sources)
        or sha256_digest(v36.executing_sources) != v36.executing_closure_digest
    ):
        raise _unavailable()
    v37_path = path.with_name("retained-annual-mapping-31b-execution-500-v37.json")
    v37_raw = v37_path.read_bytes()
    if (
        hashlib.sha256(v37_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V37_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v37 = RetainedAnnualExecutionQualificationV1.model_validate_json(v37_raw)
    if (
        v37.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v37.qualification_id != "issue500-original31b-execution-v37"
        or not set(v36.executing_sources) <= set(v37.executing_sources)
        or sha256_digest(v37.executing_sources) != v37.executing_closure_digest
    ):
        raise _unavailable()
    v38_path = path.with_name("retained-annual-mapping-31b-execution-500-v38.json")
    v38_raw = v38_path.read_bytes()
    if (
        hashlib.sha256(v38_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V38_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v38 = RetainedAnnualExecutionQualificationV1.model_validate_json(v38_raw)
    if (
        v38.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v38.qualification_id != "issue500-original31b-execution-v38"
        or not set(v37.executing_sources) <= set(v38.executing_sources)
        or sha256_digest(v38.executing_sources) != v38.executing_closure_digest
    ):
        raise _unavailable()
    v39_path = path.with_name("retained-annual-mapping-31b-execution-500-v39.json")
    v39_raw = v39_path.read_bytes()
    if (
        hashlib.sha256(v39_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V39_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v39 = RetainedAnnualExecutionQualificationV1.model_validate_json(v39_raw)
    if (
        v39.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v39.qualification_id != "issue500-original31b-execution-v39"
        or not set(v38.executing_sources) <= set(v39.executing_sources)
        or sha256_digest(v39.executing_sources) != v39.executing_closure_digest
    ):
        raise _unavailable()
    v40_path = path.with_name("retained-annual-mapping-31b-execution-500-v40.json")
    v40_raw = v40_path.read_bytes()
    if (
        hashlib.sha256(v40_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V40_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v40 = RetainedAnnualExecutionQualificationV1.model_validate_json(v40_raw)
    if (
        v40.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v40.qualification_id != "issue500-original31b-execution-v40"
        or not set(v39.executing_sources) <= set(v40.executing_sources)
        or sha256_digest(v40.executing_sources) != v40.executing_closure_digest
    ):
        raise _unavailable()
    v41_path = path.with_name("retained-annual-mapping-31b-execution-500-v41.json")
    v41_raw = v41_path.read_bytes()
    if (
        hashlib.sha256(v41_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V41_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v41 = RetainedAnnualExecutionQualificationV1.model_validate_json(v41_raw)
    if (
        v41.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v41.qualification_id != "issue500-original31b-execution-v41"
        or not set(v40.executing_sources) <= set(v41.executing_sources)
        or sha256_digest(v41.executing_sources) != v41.executing_closure_digest
    ):
        raise _unavailable()
    v42_path = path.with_name("retained-annual-mapping-31b-execution-500-v42.json")
    v42_raw = v42_path.read_bytes()
    if (
        hashlib.sha256(v42_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V42_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v42 = RetainedAnnualExecutionQualificationV1.model_validate_json(v42_raw)
    if (
        v42.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v42.qualification_id != "issue500-original31b-execution-v42"
        or not set(v41.executing_sources) <= set(v42.executing_sources)
        or sha256_digest(v42.executing_sources) != v42.executing_closure_digest
    ):
        raise _unavailable()
    v43_path = path.with_name("retained-annual-mapping-31b-execution-500-v43.json")
    v43_raw = v43_path.read_bytes()
    if (
        hashlib.sha256(v43_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V43_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v43 = RetainedAnnualExecutionQualificationV1.model_validate_json(v43_raw)
    if (
        v43.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v43.qualification_id != "issue500-original31b-execution-v43"
        or not set(v42.executing_sources) <= set(v43.executing_sources)
        or sha256_digest(v43.executing_sources) != v43.executing_closure_digest
    ):
        raise _unavailable()
    v44_path = path.with_name("retained-annual-mapping-31b-execution-500-v44.json")
    v44_raw = v44_path.read_bytes()
    if (
        hashlib.sha256(v44_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V44_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v44 = RetainedAnnualExecutionQualificationV1.model_validate_json(v44_raw)
    if (
        v44.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v44.qualification_id != "issue500-original31b-execution-v44"
        or not set(v43.executing_sources) <= set(v44.executing_sources)
        or sha256_digest(v44.executing_sources) != v44.executing_closure_digest
    ):
        raise _unavailable()
    v45_path = path.with_name("retained-annual-mapping-31b-execution-500-v45.json")
    v45_raw = v45_path.read_bytes()
    if (
        hashlib.sha256(v45_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V45_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v45 = RetainedAnnualExecutionQualificationV1.model_validate_json(v45_raw)
    if (
        v45.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v45.qualification_id != "issue500-original31b-execution-v45"
        or not set(v44.executing_sources) <= set(v45.executing_sources)
        or sha256_digest(v45.executing_sources) != v45.executing_closure_digest
    ):
        raise _unavailable()
    v46_path = path.with_name("retained-annual-mapping-31b-execution-500-v46.json")
    v46_raw = v46_path.read_bytes()
    if (
        hashlib.sha256(v46_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V46_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v46 = RetainedAnnualExecutionQualificationV1.model_validate_json(v46_raw)
    if (
        v46.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v46.qualification_id != "issue500-original31b-execution-v46"
        or not set(v45.executing_sources) <= set(v46.executing_sources)
        or sha256_digest(v46.executing_sources) != v46.executing_closure_digest
    ):
        raise _unavailable()
    v47_path = path.with_name("retained-annual-mapping-31b-execution-500-v47.json")
    v47_raw = v47_path.read_bytes()
    if (
        hashlib.sha256(v47_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V47_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v47 = RetainedAnnualExecutionQualificationV1.model_validate_json(v47_raw)
    if (
        v47.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v47.qualification_id != "issue500-original31b-execution-v47"
        or not set(v46.executing_sources) <= set(v47.executing_sources)
        or sha256_digest(v47.executing_sources) != v47.executing_closure_digest
    ):
        raise _unavailable()
    v48_path = path.with_name("retained-annual-mapping-31b-execution-500-v48.json")
    v48_raw = v48_path.read_bytes()
    if (
        hashlib.sha256(v48_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V48_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v48 = RetainedAnnualExecutionQualificationV1.model_validate_json(v48_raw)
    if (
        v48.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v48.qualification_id != "issue500-original31b-execution-v48"
        or not set(v47.executing_sources) <= set(v48.executing_sources)
        or sha256_digest(v48.executing_sources) != v48.executing_closure_digest
    ):
        raise _unavailable()
    v49_path = path.with_name("retained-annual-mapping-31b-execution-500-v49.json")
    v49_raw = v49_path.read_bytes()
    if (
        hashlib.sha256(v49_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V49_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v49 = RetainedAnnualExecutionQualificationV1.model_validate_json(v49_raw)
    if (
        v49.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v49.qualification_id != "issue500-original31b-execution-v49"
        or not set(v48.executing_sources) <= set(v49.executing_sources)
        or sha256_digest(v49.executing_sources) != v49.executing_closure_digest
    ):
        raise _unavailable()
    v50_path = path.with_name("retained-annual-mapping-31b-execution-500-v50.json")
    v50_raw = v50_path.read_bytes()
    if (
        hashlib.sha256(v50_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V50_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v50 = RetainedAnnualExecutionQualificationV1.model_validate_json(v50_raw)
    if (
        v50.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v50.qualification_id != "issue500-original31b-execution-v50"
        or not set(v49.executing_sources) <= set(v50.executing_sources)
        or sha256_digest(v50.executing_sources) != v50.executing_closure_digest
    ):
        raise _unavailable()
    v51_path = path.with_name("retained-annual-mapping-31b-execution-500-v51.json")
    v51_raw = v51_path.read_bytes()
    if (
        hashlib.sha256(v51_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V51_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v51 = RetainedAnnualExecutionQualificationV1.model_validate_json(v51_raw)
    if (
        v51.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v51.qualification_id != "issue500-original31b-execution-v51"
        or not set(v50.executing_sources) <= set(v51.executing_sources)
        or sha256_digest(v51.executing_sources) != v51.executing_closure_digest
    ):
        raise _unavailable()
    v52_path = path.with_name("retained-annual-mapping-31b-execution-500-v52.json")
    v52_raw = v52_path.read_bytes()
    if (
        hashlib.sha256(v52_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V52_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v52 = RetainedAnnualExecutionQualificationV1.model_validate_json(v52_raw)
    if (
        v52.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v52.qualification_id != "issue500-original31b-execution-v52"
        or not set(v51.executing_sources) <= set(v52.executing_sources)
        or sha256_digest(v52.executing_sources) != v52.executing_closure_digest
    ):
        raise _unavailable()
    v53_path = path.with_name("retained-annual-mapping-31b-execution-500-v53.json")
    v53_raw = v53_path.read_bytes()
    if (
        hashlib.sha256(v53_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V53_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v53 = RetainedAnnualExecutionQualificationV1.model_validate_json(v53_raw)
    if (
        v53.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v53.qualification_id != "issue500-original31b-execution-v53"
        or not set(v52.executing_sources) <= set(v53.executing_sources)
        or sha256_digest(v53.executing_sources) != v53.executing_closure_digest
    ):
        raise _unavailable()
    v54_path = path.with_name("retained-annual-mapping-31b-execution-500-v54.json")
    v54_raw = v54_path.read_bytes()
    if (
        hashlib.sha256(v54_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V54_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v54 = RetainedAnnualExecutionQualificationV1.model_validate_json(v54_raw)
    if (
        v54.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v54.qualification_id != "issue500-original31b-execution-v54"
        or not set(v53.executing_sources) <= set(v54.executing_sources)
        or sha256_digest(v54.executing_sources) != v54.executing_closure_digest
    ):
        raise _unavailable()
    v55_path = path.with_name("retained-annual-mapping-31b-execution-500-v55.json")
    v55_raw = v55_path.read_bytes()
    if (
        hashlib.sha256(v55_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V55_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v55 = RetainedAnnualExecutionQualificationV1.model_validate_json(v55_raw)
    if (
        v55.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v55.qualification_id != "issue500-original31b-execution-v55"
        or not set(v54.executing_sources) <= set(v55.executing_sources)
        or sha256_digest(v55.executing_sources) != v55.executing_closure_digest
    ):
        raise _unavailable()
    v56_path = path.with_name("retained-annual-mapping-31b-execution-500-v56.json")
    v56_raw = v56_path.read_bytes()
    if (
        hashlib.sha256(v56_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V56_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v56 = RetainedAnnualExecutionQualificationV1.model_validate_json(v56_raw)
    if (
        v56.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v56.qualification_id != "issue500-original31b-execution-v56"
        or not set(v55.executing_sources) <= set(v56.executing_sources)
        or sha256_digest(v56.executing_sources) != v56.executing_closure_digest
    ):
        raise _unavailable()
    v58_path = path.with_name("retained-annual-mapping-31b-execution-500-v58.json")
    v58_raw = v58_path.read_bytes()
    if (
        hashlib.sha256(v58_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V58_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v58 = RetainedAnnualExecutionQualificationV1.model_validate_json(v58_raw)
    if (
        v58.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v58.qualification_id != "issue500-original31b-execution-v58"
        or not set(v56.executing_sources) <= set(v58.executing_sources)
        or sha256_digest(v58.executing_sources) != v58.executing_closure_digest
    ):
        raise _unavailable()
    v59_path = path.with_name("retained-annual-mapping-31b-execution-500-v59.json")
    v59_raw = v59_path.read_bytes()
    if (
        hashlib.sha256(v59_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V59_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v59 = RetainedAnnualExecutionQualificationV1.model_validate_json(v59_raw)
    if (
        v59.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v59.qualification_id != "issue500-original31b-execution-v59"
        or v58.executing_sources != v59.executing_sources
        or sha256_digest(v59.executing_sources) != v59.executing_closure_digest
    ):
        raise _unavailable()
    v60_path = path.with_name("retained-annual-mapping-31b-execution-500-v60.json")
    v60_raw = v60_path.read_bytes()
    if (
        hashlib.sha256(v60_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V60_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v60 = RetainedAnnualExecutionQualificationV1.model_validate_json(v60_raw)
    if (
        v60.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v60.qualification_id != "issue500-original31b-execution-v60"
        or v59.executing_sources != v60.executing_sources
        or sha256_digest(v60.executing_sources) != v60.executing_closure_digest
    ):
        raise _unavailable()
    v61_path = path.with_name("retained-annual-mapping-31b-execution-500-v61.json")
    v61_raw = v61_path.read_bytes()
    if (
        hashlib.sha256(v61_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V61_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v61 = RetainedAnnualExecutionQualificationV1.model_validate_json(v61_raw)
    if (
        v61.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v61.qualification_id != "issue500-original31b-execution-v61"
        or set(v60.executing_sources) != set(v61.executing_sources)
        or {
            name
            for name, digest in v60.executing_sources.items()
            if v61.executing_sources[name] != digest
        }
        != {"valuation_preparation.py"}
        or sha256_digest(v61.executing_sources) != v61.executing_closure_digest
    ):
        raise _unavailable()
    v62_path = path.with_name("retained-annual-mapping-31b-execution-500-v62.json")
    v62_raw = v62_path.read_bytes()
    if (
        hashlib.sha256(v62_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V62_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v62 = RetainedAnnualExecutionQualificationV1.model_validate_json(v62_raw)
    if (
        v62.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v62.qualification_id != "issue500-original31b-execution-v62"
        or set(v61.executing_sources) != set(v62.executing_sources)
        or {
            name
            for name, digest in v61.executing_sources.items()
            if v62.executing_sources[name] != digest
        }
        != {"valuation_preparation.py"}
        or sha256_digest(v62.executing_sources) != v62.executing_closure_digest
    ):
        raise _unavailable()
    v63_path = path.with_name("retained-annual-mapping-31b-execution-500-v63.json")
    v63_raw = v63_path.read_bytes()
    if (
        hashlib.sha256(v63_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V63_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v63 = RetainedAnnualExecutionQualificationV1.model_validate_json(v63_raw)
    if (
        v63.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v63.qualification_id != "issue500-original31b-execution-v63"
        or set(v62.executing_sources) != set(v63.executing_sources)
        or {
            name
            for name, digest in v62.executing_sources.items()
            if v63.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v63.executing_sources) != v63.executing_closure_digest
    ):
        raise _unavailable()
    v64_path = path.with_name("retained-annual-mapping-31b-execution-500-v64.json")
    v64_raw = v64_path.read_bytes()
    if (
        hashlib.sha256(v64_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V64_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v64 = RetainedAnnualExecutionQualificationV1.model_validate_json(v64_raw)
    if (
        v64.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v64.qualification_id != "issue500-original31b-execution-v64"
        or set(v63.executing_sources) != set(v64.executing_sources)
        or {
            name
            for name, digest in v63.executing_sources.items()
            if v64.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v64.executing_sources) != v64.executing_closure_digest
    ):
        raise _unavailable()
    v66_path = path.with_name("retained-annual-mapping-31b-execution-500-v66.json")
    v66_raw = v66_path.read_bytes()
    if (
        hashlib.sha256(v66_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V66_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v66 = RetainedAnnualExecutionQualificationV1.model_validate_json(v66_raw)
    if (
        v66.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v66.qualification_id != "issue500-original31b-execution-v66"
        or set(v64.executing_sources) != set(v66.executing_sources)
        or {
            name
            for name, digest in v64.executing_sources.items()
            if v66.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v66.executing_sources) != v66.executing_closure_digest
    ):
        raise _unavailable()
    v67_path = path.with_name("retained-annual-mapping-31b-execution-500-v67.json")
    v67_raw = v67_path.read_bytes()
    if (
        hashlib.sha256(v67_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V67_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v67 = RetainedAnnualExecutionQualificationV1.model_validate_json(v67_raw)
    if (
        v67.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v67.qualification_id != "issue500-original31b-execution-v67"
        or set(v66.executing_sources) != set(v67.executing_sources)
        or {
            name
            for name, digest in v66.executing_sources.items()
            if v67.executing_sources[name] != digest
        }
        or sha256_digest(v67.executing_sources) != v67.executing_closure_digest
    ):
        raise _unavailable()
    v68_path = path.with_name("retained-annual-mapping-31b-execution-500-v68.json")
    v68_raw = v68_path.read_bytes()
    if (
        hashlib.sha256(v68_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V68_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v68 = RetainedAnnualExecutionQualificationV1.model_validate_json(v68_raw)
    if (
        v68.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v68.qualification_id != "issue500-original31b-execution-v68"
        or set(v67.executing_sources) != set(v68.executing_sources)
        or {
            name
            for name, digest in v67.executing_sources.items()
            if v68.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v68.executing_sources) != v68.executing_closure_digest
    ):
        raise _unavailable()
    v69_path = path.with_name("retained-annual-mapping-31b-execution-500-v69.json")
    v69_raw = v69_path.read_bytes()
    if (
        hashlib.sha256(v69_raw).hexdigest()
        != _BRIDGE_DIRECT_AWARD_V69_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v69 = RetainedAnnualExecutionQualificationV1.model_validate_json(v69_raw)
    if (
        v69.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v69.qualification_id != "issue500-original31b-execution-v69"
        or set(v68.executing_sources) != set(v69.executing_sources)
        or {
            name
            for name, digest in v68.executing_sources.items()
            if v69.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v69.executing_sources) != v69.executing_closure_digest
    ):
        raise _unavailable()
    v70_path = path.with_name("retained-annual-mapping-31b-execution-500-v70.json")
    v70_raw = v70_path.read_bytes()
    if hashlib.sha256(v70_raw).hexdigest() != _CLI_COMPOSITION_V70_QUALIFICATION_SHA256:
        raise _unavailable()
    v70 = RetainedAnnualExecutionQualificationV1.model_validate_json(v70_raw)
    if (
        v70.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v70.qualification_id != "issue500-original31b-execution-v70"
        or set(v69.executing_sources) != set(v70.executing_sources)
        or {
            name
            for name, digest in v69.executing_sources.items()
            if v70.executing_sources[name] != digest
        }
        != {"equity_coverage.py"}
        or sha256_digest(v70.executing_sources) != v70.executing_closure_digest
    ):
        raise _unavailable()
    v71_path = path.with_name("retained-annual-mapping-31b-execution-500-v71.json")
    v71_raw = v71_path.read_bytes()
    if hashlib.sha256(v71_raw).hexdigest() != _SOURCE_ERROR_V71_QUALIFICATION_SHA256:
        raise _unavailable()
    v71 = RetainedAnnualExecutionQualificationV1.model_validate_json(v71_raw)
    if (
        v71.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v71.qualification_id != "issue500-original31b-execution-v71"
        or set(v71.executing_sources)
        != set(v70.executing_sources) | {"content_publication.py", "source_errors.py"}
        or {
            name
            for name, digest in v70.executing_sources.items()
            if v71.executing_sources[name] != digest
        }
        != {"snapshots.py"}
        or sha256_digest(v71.executing_sources) != v71.executing_closure_digest
    ):
        raise _unavailable()
    v72_path = path.with_name("retained-annual-mapping-31b-execution-500-v72.json")
    v72_raw = v72_path.read_bytes()
    if (
        hashlib.sha256(v72_raw).hexdigest()
        != _QUARTERLY_ACCOUNTING_V72_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v72 = RetainedAnnualExecutionQualificationV1.model_validate_json(v72_raw)
    if (
        v72.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v72.qualification_id != "issue500-original31b-execution-v72"
        or set(v72.executing_sources)
        != set(v71.executing_sources) | {"quarterly_accounting_contracts.py"}
        or {
            name
            for name, digest in v71.executing_sources.items()
            if v72.executing_sources[name] != digest
        }
        != {"quarterly_capital_fact_set.py", "quarterly_mapping.py"}
        or sha256_digest(v72.executing_sources) != v72.executing_closure_digest
    ):
        raise _unavailable()
    v73_path = path.with_name("retained-annual-mapping-31b-execution-500-v73.json")
    v73_raw = v73_path.read_bytes()
    if hashlib.sha256(v73_raw).hexdigest() != _METADATA_BUDGET_V73_QUALIFICATION_SHA256:
        raise _unavailable()
    v73 = RetainedAnnualExecutionQualificationV1.model_validate_json(v73_raw)
    if (
        v73.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v73.qualification_id != "issue500-original31b-execution-v73"
        or set(v73.executing_sources)
        != set(v72.executing_sources) | {"metadata_budget.py"}
        or {
            name
            for name, digest in v72.executing_sources.items()
            if v73.executing_sources[name] != digest
        }
        != {"metadata.py"}
        or sha256_digest(v73.executing_sources) != v73.executing_closure_digest
    ):
        raise _unavailable()
    v74_path = path.with_name("retained-annual-mapping-31b-execution-500-v74.json")
    v74_raw = v74_path.read_bytes()
    if (
        hashlib.sha256(v74_raw).hexdigest()
        != _MAPPING_COMPUTATION_V74_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v74 = RetainedAnnualExecutionQualificationV1.model_validate_json(v74_raw)
    if (
        v74.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v74.qualification_id != "issue500-original31b-execution-v74"
        or v74.executing_sources.keys() != v73.executing_sources.keys()
        or {
            name
            for name, digest in v73.executing_sources.items()
            if v74.executing_sources[name] != digest
        }
        != {"mapping_computation.py"}
        or sha256_digest(v74.executing_sources) != v74.executing_closure_digest
    ):
        raise _unavailable()
    v75_path = path.with_name("retained-annual-mapping-31b-execution-500-v75.json")
    v75_raw = v75_path.read_bytes()
    if (
        hashlib.sha256(v75_raw).hexdigest()
        != _MAPPING_EVIDENCE_V75_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v75 = RetainedAnnualExecutionQualificationV1.model_validate_json(v75_raw)
    if (
        v75.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v75.qualification_id != "issue500-original31b-execution-v75"
        or v75.executing_sources.keys() != v74.executing_sources.keys()
        or {
            name
            for name, digest in v74.executing_sources.items()
            if v75.executing_sources[name] != digest
        }
        != {"automatic_mapping.py", "automatic_mapping_evidence.py"}
        or sha256_digest(v75.executing_sources) != v75.executing_closure_digest
    ):
        raise _unavailable()
    v76_path = path.with_name("retained-annual-mapping-31b-execution-500-v76.json")
    v76_raw = v76_path.read_bytes()
    if hashlib.sha256(v76_raw).hexdigest() != _PARSER_OUTPUT_V76_QUALIFICATION_SHA256:
        raise _unavailable()
    v76 = RetainedAnnualExecutionQualificationV1.model_validate_json(v76_raw)
    if (
        v76.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v76.qualification_id != "issue500-original31b-execution-v76"
        or v76.executing_sources.keys()
        != v75.executing_sources.keys() | {"parser_output_contracts.py"}
        or {
            name
            for name, digest in v75.executing_sources.items()
            if v76.executing_sources[name] != digest
        }
        != {
            "accounting_roles.py",
            "arelle_parser.py",
            "automatic_mapping.py",
            "award_disclosures.py",
        }
        or sha256_digest(v76.executing_sources) != v76.executing_closure_digest
    ):
        raise _unavailable()
    v77_path = path.with_name("retained-annual-mapping-31b-execution-500-v77.json")
    v77_raw = v77_path.read_bytes()
    if (
        hashlib.sha256(v77_raw).hexdigest()
        != _CLEAN_CAPABILITY_CUTOVER_V77_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v77 = RetainedAnnualExecutionQualificationV1.model_validate_json(v77_raw)
    if (
        v77.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v77.qualification_id != "issue500-original31b-execution-v77"
        or v77.executing_sources.keys() != v76.executing_sources.keys()
        or {
            name
            for name, digest in v76.executing_sources.items()
            if v77.executing_sources[name] != digest
        }
        != {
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
        or sha256_digest(v77.executing_sources) != v77.executing_closure_digest
    ):
        raise _unavailable()
    v78_path = path.with_name("retained-annual-mapping-31b-execution-500-v78.json")
    v78_raw = v78_path.read_bytes()
    if (
        hashlib.sha256(v78_raw).hexdigest()
        != _CLEAN_SYMBOL_CUTOVER_V78_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v78 = RetainedAnnualExecutionQualificationV1.model_validate_json(v78_raw)
    if (
        v78.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v78.qualification_id != "issue500-original31b-execution-v78"
        or v78.executing_sources.keys() != v77.executing_sources.keys()
        or {
            name
            for name, digest in v77.executing_sources.items()
            if v78.executing_sources[name] != digest
        }
        != _CLEAN_SYMBOL_CUTOVER_V78_CHANGED_SOURCES
        or sha256_digest(v78.executing_sources) != v78.executing_closure_digest
    ):
        raise _unavailable()
    v79_path = path.with_name("retained-annual-mapping-31b-execution-500-v79.json")
    v79_raw = v79_path.read_bytes()
    if (
        hashlib.sha256(v79_raw).hexdigest()
        != _CLEAN_SYMBOL_CUTOVER_V79_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v79 = RetainedAnnualExecutionQualificationV1.model_validate_json(v79_raw)
    if (
        v79.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v79.qualification_id != "issue500-original31b-execution-v79"
        or v79.executing_sources.keys() != v78.executing_sources.keys()
        or {
            name
            for name, digest in v78.executing_sources.items()
            if v79.executing_sources[name] != digest
        }
        != _CLEAN_SYMBOL_CUTOVER_V79_CHANGED_SOURCES
        or sha256_digest(v79.executing_sources) != v79.executing_closure_digest
    ):
        raise _unavailable()
    v80_path = path.with_name("retained-annual-mapping-31b-execution-500-v80.json")
    v80_raw = v80_path.read_bytes()
    if (
        hashlib.sha256(v80_raw).hexdigest()
        != _CLEAN_SYMBOL_CUTOVER_V80_QUALIFICATION_SHA256
    ):
        raise _unavailable()
    v80 = RetainedAnnualExecutionQualificationV1.model_validate_json(v80_raw)
    if (
        v80.original_certificate_sha256 != _CERTIFICATE_SHA256
        or v80.qualification_id != "issue500-original31b-execution-v80"
        or v80.executing_sources.keys() != v79.executing_sources.keys()
        or {
            name
            for name, digest in v79.executing_sources.items()
            if v80.executing_sources[name] != digest
        }
        != _CLEAN_SYMBOL_CUTOVER_V80_CHANGED_SOURCES
        or sha256_digest(v80.executing_sources) != v80.executing_closure_digest
    ):
        raise _unavailable()
    policy = RetainedAnnualMappingPolicy(
        certificate,
        approval=_APPROVED,
        executing_sources=v80.executing_sources,
    )
    policy._require_current()
    return policy
