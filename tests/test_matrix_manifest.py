import json
from pathlib import Path

from tools.protect import manifest, matrix, tmd


def test_default_matrix_has_19_cells():
    cells = matrix.generate_cells()
    assert len(cells) == 19


def test_base_cells_cover_all_variants():
    cells = matrix.generate_cells()
    base = [c for c in cells if c.version == "3.2.4" and c.arch == "x64" and c.bundler == "plain"]
    assert sorted(c.variant for c in base) == sorted(tmd.variant_names())
    assert len(base) == 2 + len(tmd.PROTECTION_OPTIONS)


def test_cells_are_unique():
    cells = matrix.generate_cells()
    keys = {(c.version, c.arch, c.bundler, c.variant) for c in cells}
    assert len(keys) == len(cells)


def test_correlation_axes():
    cells = matrix.generate_cells()
    axis = [c for c in cells if not (c.version == "3.2.4" and c.arch == "x64" and c.bundler == "plain")]
    assert len(axis) == 8

    version_axis = [c for c in axis if c.version == "3.1.8.0"]
    arch_axis = [c for c in axis if c.arch == "x86"]
    bundled_axis = [c for c in axis if c.bundler == "bundled"]

    assert {c.variant for c in version_axis} == {"baseline", "all_on"}
    assert {c.variant for c in arch_axis} == {"baseline", "all_on"}
    assert {c.variant for c in bundled_axis} == set(tmd.bundled_variant_names())
    assert "xb__HOOK_GETPROFILE" in {c.variant for c in bundled_axis}
    assert "xb__MAXIMIZE_SPEED" in {c.variant for c in bundled_axis}


def test_cell_naming_and_paths():
    c = matrix.Cell("3.2.4", "x64", "plain", "opt__ANTIDEBUG")
    assert c.output_name == "opt__ANTIDEBUG.exe"
    assert c.tmd_name == "opt__ANTIDEBUG.tmd"
    assert c.rel_dir() == Path("3.2.4") / "x64" / "plain"
    assert not c.bundled
    assert matrix.Cell("3.2.4", "x64", "bundled", "baseline").bundled


def test_flipped_keys_variants():
    assert manifest.flipped_keys("baseline") == {}
    assert manifest.flipped_keys("opt__ANTIDEBUG") == {"OPTION_PROTECTION_IS_ANTIDEBUG": "true"}
    assert manifest.flipped_keys("opt__VMWARE_SUPPORT") == {"OPTION_PROTECTION_IS_VMWARE_SUPPORT": "false"}
    comp = manifest.flipped_keys("opt__COMPRESSION")
    assert len(comp) == 3 and all(v == "true" for v in comp.values())
    assert set(manifest.flipped_keys("all_on")) == set(tmd.ALL_PROTECTION_KEYS)
    assert set(manifest.flipped_keys("all_on", bundled=True)) == set(
        tmd.ALL_PROTECTION_KEYS
    ) | set(tmd.ALL_XBUNDLER_KEYS)
    assert set(manifest.flipped_keys("xb__HOOK_GETPROFILE", bundled=True)) == {
        "OPTION_XBUNDLER_HOOK_FIND_NEXT_FILE",
        "OPTION_XBUNDLER_IS_SUPPORT_GETPRIVATEPROFILE",
    }
    assert manifest.flipped_keys("xb__MAXIMIZE_SPEED", bundled=True) == {
        "OPTION_XBUNDLER_MAXIMIZE_SPEED": "true"
    }


def test_sha256_file(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"abc")
    assert manifest.sha256_file(f) == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_make_entry_and_write_manifest(tmp_path):
    src = tmp_path / "cli.exe"
    src.write_bytes(b"MZsource")
    out = tmp_path / "opt__ANTIDEBUG.exe"
    out.write_bytes(b"MZprotected")

    cell = matrix.Cell("3.2.4", "x64", "plain", "opt__ANTIDEBUG")
    entry = manifest.make_entry(cell, src, out)
    assert entry.flipped_keys == {"OPTION_PROTECTION_IS_ANTIDEBUG": "true"}
    assert entry.source_sha256 and entry.output_sha256
    assert entry.source_sha256 != entry.output_sha256

    path = manifest.write_manifest(tmp_path / "md", {entry.output: entry})
    loaded = json.loads(Path(path).read_text(encoding="utf-8"))
    assert loaded["opt__ANTIDEBUG.exe"]["variant"] == "opt__ANTIDEBUG"
    assert loaded["opt__ANTIDEBUG.exe"]["version"] == "3.2.4"


def test_format_plan_mentions_count():
    cells = matrix.generate_cells()
    text = matrix.format_plan(cells, Path("out"))
    assert "19" in text
