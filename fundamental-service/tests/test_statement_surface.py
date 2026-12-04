from pathlib import Path

from fundamental_service.arelle_parser import (
    ArelleValidationProfileV1,
    parse_filing_offline,
)


def test_parser_retains_untagged_money_and_explicit_nil_source_cells(tmp_path):
    (tmp_path / "simple.xsd").write_bytes(
        (Path(__file__).parent / "fixtures/simple.xsd").read_bytes()
    )
    filing = tmp_path / "statement.xhtml"
    filing.write_text("""<html xmlns="http://www.w3.org/1999/xhtml"
      xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"
      xmlns:xbrli="http://www.xbrl.org/2003/instance"
      xmlns:link="http://www.xbrl.org/2003/linkbase"
      xmlns:xlink="http://www.w3.org/1999/xlink"
      xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xmlns:ex="http://example.test/gaap"><head><title>Statement</title></head><body>
      <div style="display:none"><ix:header><ix:references>
      <link:schemaRef xlink:type="simple" xlink:href="simple.xsd"/>
      </ix:references><ix:resources>
      <xbrli:context id="current"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">1</xbrli:identifier></xbrli:entity>
      <xbrli:period><xbrli:instant>2024-12-31</xbrli:instant></xbrli:period></xbrli:context>
      <xbrli:unit id="usd"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
      </ix:resources></ix:header></div>
      <table><tr><td>Reported</td><td><ix:nonFraction name="ex:Revenue" contextRef="current" unitRef="usd" decimals="0">100</ix:nonFraction></td></tr>
      <tr><td>Untagged claim</td><td>25</td></tr>
      <tr><td>Note reference</td><td><ix:nonFraction name="ex:Revenue" contextRef="current" unitRef="usd" xsi:nil="true"/></td></tr></table>
      </body></html>""")
    report = parse_filing_offline(
        filing,
        profile=ArelleValidationProfileV1(profile_id="source-surface-fixture"),
        taxonomy_version="fixture",
    )
    assert report.statement_structure is not None
    surface = report.statement_structure.model_dump(mode="json").get("surface_evidence")
    assert surface is not None, (
        "untagged monetary rows and explicit nil need source evidence"
    )
    rows = surface["rows"]
    assert [row["cells"][1]["text"] for row in rows] == ["100", "25", ""]
    assert rows[1]["cells"][1]["fact_digests"] == []
    assert rows[1]["cells"][1]["unmapped_text"][0][1] == "25"
    assert len(rows[2]["cells"][1]["nil_fact_digests"]) == 1
    assert rows[0]["cells"][1]["nil_fact_digests"] == []
