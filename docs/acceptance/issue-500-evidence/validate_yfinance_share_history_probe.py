from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
import json
import lzma
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RECEIPT = ROOT / "yfinance-share-history-probe.json"


def main() -> None:
    receipt = json.loads(RECEIPT.read_text())
    observations: dict[str, dict[str, object]] = {}

    for capture in receipt["captures"]:
        retained = (ROOT / capture["raw_response_file"]).read_bytes()
        raw = lzma.decompress(retained)
        digest = sha256(raw).hexdigest()
        assert digest == capture["response_sha256"]
        assert len(raw) == capture["response_bytes"]

        body = json.loads(raw)
        result = body["timeseries"]["result"][0]
        assert result["meta"]["symbol"] == [capture["ticker"]]
        assert result["meta"]["type"] == ["shares_out"]

        timestamps = result["timestamp"]
        values = result["shares_out"]
        assert len(timestamps) == len(values) == capture["response_timestamp_count"]
        assert len(values) == capture["response_shares_out_count"]
        assert all(
            isinstance(value, int) and not isinstance(value, bool) for value in values
        )

        dates = [
            datetime.fromtimestamp(timestamp, UTC).date().isoformat()
            for timestamp in timestamps
        ]
        dated_values: dict[str, list[int]] = {}
        for day, value in zip(dates, values, strict=True):
            dated_values.setdefault(day, []).append(value)
        duplicates = {
            day: entries for day, entries in dated_values.items() if len(entries) > 1
        }
        assert duplicates == capture["duplicate_local_dates"]

        observations[capture["ticker"]] = {
            "raw_response_sha256": digest,
            "raw_response_bytes": len(raw),
            "observation_count": len(values),
            "duplicate_local_dates": duplicates,
            "dated_values": dated_values,
        }

    tesla = observations["TSLA"]
    assert tesla["dated_values"]["2024-02-01"] == [3257910016, 3184790016]
    assert tesla["dated_values"]["2024-03-01"] == [3184790016]

    brid_capture = next(
        item for item in receipt["captures"] if item["ticker"] == "BRID"
    )
    brid = observations["BRID"]
    sec_witness = brid_capture["sec_original_witness"]
    yahoo_value = brid["dated_values"]["2024-11-01"][0]
    sec_value = sec_witness["reported_value"]
    difference = Decimal(yahoo_value) - Decimal(sec_value)
    assert yahoo_value == 9076830
    assert sec_value == 9076832
    assert difference == Decimal(-2)

    report = {
        "schema": "issue500-yfinance-share-history-verification-v1",
        "raw_sources_verified": len(observations),
        "observations": {
            "TSLA_2024-02-01": tesla["dated_values"]["2024-02-01"],
            "TSLA_2024-03-01": tesla["dated_values"]["2024-03-01"],
            "BRID_2024-11-01_yahoo_shares_out": yahoo_value,
            "BRID_2024-11-01_sec_common_shares": sec_value,
            "BRID_yahoo_minus_sec": str(difference),
        },
        "decision": "The raw observations reproduce the candidate conflict and do not establish diluted-share eligibility.",
    }
    output = ROOT / "yfinance-share-history-verification.json"
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
