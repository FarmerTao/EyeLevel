"""The `eyelevel` command: output formats, files, batches and exit codes."""

import json

import pytest
from test_audit import MapFetcher, result, shop_routes
from test_diagnosis import READY_URL, ready_routes

from eyelevel import cli
from eyelevel.audit.engine import audit_url as real_audit

URL = "https://shop.example/products/case"


@pytest.fixture
def fake_net(monkeypatch):
    """Route every audit through fixture responses instead of the network."""
    routes = {**shop_routes(), **ready_routes()}
    calls = []

    def audit(url, **kwargs):
        calls.append((url, dict(kwargs)))
        kwargs.pop("timeout_s", None)
        return real_audit(url, fetcher=MapFetcher(routes), **kwargs)

    monkeypatch.setattr(cli, "audit_url", audit)
    return routes, calls


def test_summary_is_the_default(fake_net, capsys):
    assert cli.main(["audit", URL]) == 0
    out = capsys.readouterr().out
    assert "NEEDS WORK" in out
    assert "Can agents fetch it?" in out
    assert "Fix first" in out
    assert "1. [high] Structured price and page price do not match" in out
    assert "\033[" not in out  # not a terminal, so no colour


def test_summary_in_chinese(fake_net, capsys):
    assert cli.main(["audit", URL, "--lang", "zh"]) == 0
    out = capsys.readouterr().out
    assert "需要改进" in out
    assert "先修这些" in out


def test_json_and_markdown_formats(fake_net, capsys):
    assert cli.main(["audit", URL, "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["diagnosis"]["verdict"] == "needs_work"
    assert cli.main(["audit", URL, "--format", "markdown"]) == 0
    assert capsys.readouterr().out.startswith("# EyeLevel audit report")


def test_files_are_written(fake_net, tmp_path, capsys):
    json_path = tmp_path / "out" / "report.json"
    md_path = tmp_path / "report.md"
    assert cli.main(["audit", URL, "--json", str(json_path), "--markdown", str(md_path)]) == 0
    assert json.loads(json_path.read_text())["input_url"] == URL
    assert md_path.read_text().startswith("# EyeLevel audit report")
    assert "NEEDS WORK" in capsys.readouterr().out


def test_batch_with_out_dir_and_urls_file(fake_net, tmp_path, capsys):
    listing = tmp_path / "urls.txt"
    listing.write_text(f"# product pages\n{READY_URL}\n\n", encoding="utf-8")
    out_dir = tmp_path / "reports"
    assert cli.main(["audit", URL, "--urls-file", str(listing), "--out-dir", str(out_dir)]) == 0
    names = sorted(path.name for path in out_dir.iterdir())
    assert names == [
        "shop-example-products-aurora.json",
        "shop-example-products-aurora.md",
        "shop-example-products-case.json",
        "shop-example-products-case.md",
    ]
    out = capsys.readouterr().out
    table = out.split("Verdict")[-1]
    assert "Needs work" in table and "Ready" in table and READY_URL in table


def test_fail_on_and_fail_under(fake_net, capsys):
    assert cli.main(["audit", URL, "--fail-on", "needs-work"]) == 1
    assert cli.main(["audit", URL, "--fail-on", "blocked"]) == 0
    assert cli.main(["audit", URL, "--fail-under", "90"]) == 1
    assert cli.main(["audit", URL, "--fail-under", "50"]) == 0
    assert cli.main(["audit", READY_URL, "--fail-on", "needs-work", "--fail-under", "100"]) == 0
    capsys.readouterr()


def test_inconclusive_check_exits_3(fake_net, capsys):
    routes, _ = fake_net
    routes[URL] = result(URL, "slow down", status=429, content_type="text/plain")
    assert cli.main(["audit", URL]) == 0
    assert cli.main(["audit", URL, "--fail-on", "blocked"]) == 3
    assert "INCONCLUSIVE" in capsys.readouterr().out


def test_bad_input(fake_net, tmp_path, capsys):
    assert cli.main(["audit"]) == 2
    assert cli.main(["audit", URL, READY_URL, "--json", str(tmp_path / "x.json")]) == 2
    assert cli.main(["audit", "ftp://shop.example/x"]) == 2
    assert cli.main(["audit", URL, "--max-pages", "0"]) == 2
    assert cli.main(["audit", "--urls-file", str(tmp_path / "missing.txt")]) == 2
    assert "eyelevel audit" in capsys.readouterr().err


def test_timeout_and_options_reach_the_engine(fake_net, capsys):
    _, calls = fake_net
    assert cli.main(["audit", URL, "--timeout", "30", "--max-pages", "2", "--probe-ua", "-q"]) == 0
    url, kwargs = calls[-1]
    assert url == URL
    assert kwargs["timeout_s"] == 30.0
    assert kwargs["max_pages"] == 2
    assert kwargs["probe_ua"] is True
    capsys.readouterr()


def test_bots_and_layers_tables(capsys):
    assert cli.main(["bots"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0].split() == ["token", "operator", "purpose", "scored", "verified"]
    assert "OAI-SearchBot" in out
    assert cli.main(["bots", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["bots"]
    assert cli.main(["layers"]) == 0
    assert "audit" in capsys.readouterr().out
