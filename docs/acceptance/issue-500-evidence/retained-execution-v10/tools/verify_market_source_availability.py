from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

urls = {
    "damodaran_country_erp": "https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctryprem.xlsx",
    "damodaran_industry_capital": "https://pages.stern.nyu.edu/~adamodar/pc/datasets/wacc.xls",
    "damodaran_terms": "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datahistory.html",
    "stern_www_country_erp_redirect": "https://www.stern.nyu.edu/~adamodar/pc/datasets/ctryprem.xlsx",
    "damodaran_www_country_erp_redirect": "https://www.damodaran.com/pc/datasets/ctryprem.xlsx",
}
results = []
for name, url in urls.items():
    completed = subprocess.run(
        [
            "curl",
            "--connect-timeout",
            "5",
            "--max-time",
            "10",
            "-sS",
            "-I",
            "-o",
            "/dev/null",
            "-w",
            "status=%{http_code} remote_ip=%{remote_ip} ssl_verify=%{ssl_verify_result} redirect=%{redirect_url} effective=%{url_effective}",
            url,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    results.append(
        {
            "name": name,
            "url": url,
            "command": [
                "curl",
                "--connect-timeout",
                "5",
                "--max-time",
                "10",
                "-sS",
                "-I",
                "-o",
                "/dev/null",
                "-w",
                "status=%{http_code} remote_ip=%{remote_ip} ssl_verify=%{ssl_verify_result} redirect=%{redirect_url} effective=%{url_effective}",
                url,
            ],
            "exit_code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    )

payload = {
    "protocol": "issue500-market-source-availability-probe-v1",
    "captured_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    "results": results,
    "scope": "Bounded endpoint availability only; no response body or market value is treated as source evidence.",
}
raw = (
    json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
).encode()
out = Path(__file__).resolve().parents[1] / "market-source-availability.json"
out.write_bytes(raw)
print(
    json.dumps(
        {
            "path": str(out),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "results": results,
        },
        ensure_ascii=False,
    )
)
