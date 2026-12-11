from pathlib import Path

from tools.protect import check, tmd
from tools.protect import __main__ as orch

BASELINE = Path(__file__).resolve().parents[1] / "tmd" / "baseline.tmd"
EXAMPLE_VERSIONS = Path(__file__).resolve().parents[1] / "versions.example.yaml"


def test_roundtrip_ok_when_identical(tmp_path):
    proj = tmd.render(
        BASELINE, variant="antidebug_on",
        input_file="i", output_file="o", bundled=False,
    )
    p = tmp_path / "v.tmd"
    proj.save(p)
    rep = check.check_tmd_roundtrip("3.2.4", proj.as_dict(), p)
    assert rep.ok
    assert not rep.missing and not rep.changed


def test_roundtrip_detects_missing_and_changed(tmp_path):
    proj = tmd.render(
        BASELINE, variant="baseline",
        input_file="i", output_file="o", bundled=False,
    )
    before = proj.as_dict()
    proj._items.pop("OPTION_MACROS_INTEGRITY_CHECKS")
    proj.set("OPTION_PROTECTION_IS_ANTIDEBUG", "true")
    p = tmp_path / "v.tmd"
    proj.save(p)
    rep = check.check_tmd_roundtrip("3.1.8.0", before, p)
    assert not rep.ok
    assert "OPTION_MACROS_INTEGRITY_CHECKS" in rep.missing
    assert "OPTION_PROTECTION_IS_ANTIDEBUG" in rep.changed


def test_roundtrip_added_keys_still_ok(tmp_path):
    proj = tmd.render(
        BASELINE, variant="baseline",
        input_file="i", output_file="o", bundled=False,
    )
    before = proj.as_dict()
    proj.set("OPTION_SOME_NEW_DEFAULT", "false")
    p = tmp_path / "v.tmd"
    proj.save(p)
    rep = check.check_tmd_roundtrip("3.2.4", before, p)
    assert rep.ok
    assert "OPTION_SOME_NEW_DEFAULT" in rep.added


def test_select_cells_smoke():
    args = orch.parse_args(["--smoke"])
    cells = orch.select_cells(args, ["3.1.8.0", "3.2.4"])
    assert len(cells) == 4
    assert {c.variant for c in cells} == {"baseline", "all_on"}
    assert all(c.arch == "x64" and c.bundler == "plain" for c in cells)


def test_select_cells_variant_filter():
    args = orch.parse_args(["--variant", "compression_on"])
    cells = orch.select_cells(args, ["3.1.8.0", "3.2.4"])
    assert all(c.variant == "compression_on" for c in cells)
    assert len(cells) == 2


def test_dry_run_returns_zero(capsys):
    rc = orch.run(["--dry-run", "--versions", str(EXAMPLE_VERSIONS)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "34" in out
