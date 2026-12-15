from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
import lzma
from pathlib import Path

import pandas as pd
import yfinance as yf
from yfinance import utils


ROOT = Path(__file__).resolve().parent
CASES = (
    {
        "ticker": "TSLA",
        "start": "2023-01-01",
        "end": "2024-03-02",
        "cutoff": "2024-03-01T00:00:00Z",
        "accession": "0001628280-24-002390",
        "period_end": "2023-12-31",
        "raw_response_file": "tsla-shares-out-2023-2024.json.xz",
    },
    {
        "ticker": "BRID",
        "start": "2024-10-15",
        "end": "2024-11-16",
        "cutoff": "2025-03-01T00:00:00Z",
        "accession": "0001493152-25-004182",
        "period_end": "2024-11-01",
        "raw_response_file": "brid-shares-out-2024.json.xz",
    },
)
BRID_WITNESS = {
    "form": "10-K",
    "accession": "0001493152-25-004182",
    "filed_at": "2025-01-29T22:29:12Z",
    "report_date": "2024-11-01",
    "source_url": "https://www.sec.gov/Archives/edgar/data/14177/000149315225004182/form10-k.htm",
    "source_sha256": "50cc3fb40fabd5eb8682544bc522e4dc75feac9a58058a2dcd069e276c14fce9",
    "reported_value": 9076832,
    "reported_role": "common shares issued and outstanding",
    "unit": "shares",
    "location": "Consolidated Balance Sheets, printed page 27; report date instant 2024-11-01",
}


def _raw_url_and_params(
    ticker: yf.Ticker, case: dict[str, str]
) -> tuple[str, dict[str, int | str]]:
    timezone_name = ticker._get_ticker_tz(timeout=10)
    start_epoch = utils._parse_user_dt(case["start"], timezone_name)
    end_epoch = utils._parse_user_dt(case["end"], timezone_name)
    start_local = (
        pd.Timestamp.fromtimestamp(start_epoch)
        .tz_localize("UTC")
        .tz_convert(timezone_name)
        .floor("D")
    )
    end_local = (
        pd.Timestamp.fromtimestamp(end_epoch)
        .tz_localize("UTC")
        .tz_convert(timezone_name)
        .ceil("D")
    )
    params: dict[str, int | str] = {
        "symbol": case["ticker"],
        "period1": int(start_local.timestamp()),
        "period2": int(end_local.timestamp()),
    }
    endpoint = (
        "https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/"
        f"timeseries/{case['ticker']}"
    )
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"{endpoint}?{query}", params


def main() -> None:
    captures: list[dict[str, object]] = []
    for case in CASES:
        captured_at = datetime.now(UTC).isoformat()
        ticker = yf.Ticker(case["ticker"])
        series = ticker.get_shares_full(start=case["start"], end=case["end"])
        if series is None:
            raise RuntimeError(
                f"Yahoo returned no shares_out series for {case['ticker']}"
            )

        url, params = _raw_url_and_params(ticker, case)
        response = ticker._data.cache_get(url=url)
        raw = response.content
        body = json.loads(raw)
        result = body["timeseries"]["result"][0]
        timestamps = result["timestamp"]
        values = result["shares_out"]
        if len(timestamps) != len(values):
            raise ValueError("Yahoo timestamp and shares_out counts differ")

        series_pairs = [
            (index.strftime("%Y-%m-%d"), int(value)) for index, value in series.items()
        ]
        response_pairs = [
            (datetime.fromtimestamp(timestamp, UTC).date().isoformat(), value)
            for timestamp, value in zip(timestamps, values, strict=True)
        ]
        if series_pairs != response_pairs:
            raise ValueError("yfinance series differs from its retained raw response")

        date_counts = Counter(day for day, _ in response_pairs)
        duplicates = {
            day: [value for row_day, value in response_pairs if row_day == day]
            for day, count in date_counts.items()
            if count > 1
        }
        raw_path = ROOT / case["raw_response_file"]
        raw_path.write_bytes(lzma.compress(raw, format=lzma.FORMAT_XZ))

        capture: dict[str, object] = {
            **case,
            "captured_at_utc": captured_at,
            "yfinance_version": yf.__version__,
            "method": "Ticker.get_shares_full",
            "source_endpoint": url.split("?", 1)[0],
            "request_parameters": params,
            "http_status": response.status_code,
            "response_sha256": sha256(raw).hexdigest(),
            "response_bytes": len(raw),
            "response_result_keys": sorted(result),
            "response_timestamp_count": len(timestamps),
            "response_shares_out_count": len(values),
            "response_shares_out_json_types": sorted(
                {type(value).__name__ for value in values}
            ),
            "series_rows": len(series_pairs),
            "duplicate_local_dates": duplicates,
            "period_end_yfinance_values": [
                value for day, value in response_pairs if day == case["period_end"]
            ],
            "raw_response_file": raw_path.name,
        }
        if case["ticker"] == "BRID":
            capture["sec_original_witness"] = BRID_WITNESS
        if case["ticker"] == "TSLA":
            capture["valuation_cutoff_yfinance_values"] = [
                value for day, value in response_pairs if day == "2024-03-01"
            ]
        captures.append(capture)

    receipt = {
        "schema": "issue500-yfinance-historical-share-probe-v1",
        "assessment": "Candidate-only. Not admitted as a Fundamental Service bridge role.",
        "captures": captures,
        "limitations": [
            "The yfinance series reports shares_out, not diluted shares or award/convertible increments.",
            "The response has no SEC accession, original filing identity, disclosure context, or filing availability timestamp.",
            "Tesla has conflicting values for duplicate local dates, including two values on 2024-02-01.",
            "BRID shares_out on 2024-11-01 differs by two shares from the SEC FY2024 Consolidated Balance Sheets.",
            "The existing Core .info provider still exposes request-time floats without retained response bytes or a share measurement date.",
        ],
        "decision": "Do not use these observations as the formal diluted-share denominator. Keep source conflicts explicit and use source-qualified Service evidence.",
    }
    (ROOT / "yfinance-share-history-probe.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
