from pathlib import Path

import pytest

from tools.protect import tmd

BASELINE = Path(__file__).resolve().parents[1] / "tmd" / "baseline.tmd"


def load():
    return tmd.TmdProject.load(BASELINE)


def test_baseline_all_protection_off():
    proj = load()
    for key in tmd.ALL_PROTECTION_KEYS:
        assert proj.get(key) == tmd.off_value(key), key


def test_variant_names_count():
    names = tmd.variant_names()
    assert names[0] == "baseline"
    assert names[-1] == "all_on"
    assert len(names) == 2 + len(tmd.PROTECTION_OPTIONS)


def test_single_boolean_flip_isolates_one_key():
    proj = load()
    proj.apply_variant("antidebug_on")
    assert proj.get("OPTION_PROTECTION_IS_ANTIDEBUG") == "true"
    for key in tmd.ALL_PROTECTION_KEYS:
        if key != "OPTION_PROTECTION_IS_ANTIDEBUG":
            assert proj.get(key) == tmd.off_value(key), key


def test_vmware_support_is_inverted():
    proj = load()
    assert proj.get("OPTION_PROTECTION_IS_VMWARE_SUPPORT") == "true"
    proj.apply_variant("vm_detection_on")
    assert proj.get("OPTION_PROTECTION_IS_VMWARE_SUPPORT") == "false"
    proj.apply_variant("baseline")
    assert proj.get("OPTION_PROTECTION_IS_VMWARE_SUPPORT") == "true"


def test_compression_flips_all_three_subkeys():
    proj = load()
    proj.apply_variant("compression_on")
    for key, on in tmd.PROTECTION_OPTIONS["compression_on"]:
        assert proj.get(key) == on == "true", key
    assert proj.get("OPTION_PROTECTION_IS_ANTIDEBUG") == "false"


def test_all_on_sets_every_controlled_key():
    proj = load()
    proj.apply_variant("all_on")
    for key in tmd.ALL_PROTECTION_KEYS:
        assert proj.get(key) == tmd.on_value(key), key


def test_fixed_keys_untouched_by_variant():
    proj = load()
    proj.apply_variant("all_on")
    assert proj.get("OPTION_VIRTUAL_MACHINE_NUMBER") == "1"
    assert proj.get("OPTION_PROTECTION_IS_SPEED_OVER_PROTECTION") == "true"
    assert proj.get("OPTION_PROTECTION_IS_SIZE_OVER_PROTECTION") == "false"


def test_unknown_variant_raises():
    proj = load()
    with pytest.raises(ValueError):
        proj.apply_variant("nope_on")


def test_set_io():
    proj = load()
    proj.set_io(r"C:\in\cli.exe", r"C:\out\opt__ANTIDEBUG.exe")
    assert proj.get("INPUT_FILE_NAME") == r"C:\in\cli.exe"
    assert proj.get("OUTPUT_FILE_NAME") == r"C:\out\opt__ANTIDEBUG.exe"


def test_bundler_enabled_injects_two_files():
    proj = load()
    proj.set_bundler(True)
    assert proj.get("OPTION_XBUNDLER_IS_ENABLED") == "true"
    assert proj.get("OPTION_XBUNDLER_NUMBER_FILES") == "2"
    assert proj.get("OPTION_XBUNDLER_FILE_NAME_AT_0").endswith("mylib.dll")
    assert proj.get("OPTION_XBUNDLER_FILE_VIRTUAL_PATH_AT_0").endswith("mylib.dll")
    assert proj.get("OPTION_XBUNDLER_FILE_NAME_AT_1").endswith("data.bin")
    assert proj.get("OPTION_XBUNDLER_FILE_TYPE_AT_1") == "EXTRACT_NEVER"


def test_bundler_disabled_clears_entries():
    proj = load()
    proj.set_bundler(True)
    proj.set_bundler(False)
    assert proj.get("OPTION_XBUNDLER_IS_ENABLED") == "false"
    assert proj.get("OPTION_XBUNDLER_NUMBER_FILES") == "0"
    assert not any(k.startswith("OPTION_XBUNDLER_FILE_") for k in proj.keys())


def test_bundled_variant_names():
    names = tmd.bundled_variant_names()
    assert names[0] == "baseline"
    assert names[-1] == "all_on"
    assert "xbundler_findnextfile_getprofile_on" in names
    assert "xbundler_maximize_speed_on" in names
    assert len(names) == 2 + len(tmd.XBUNDLER_OPTIONS)


def test_render_bundled_xbundler_group_variant():
    proj = tmd.render(
        BASELINE, variant="xbundler_findnextfile_getprofile_on",
        input_file="i", output_file="o", bundled=True,
    )
    assert proj.get("OPTION_XBUNDLER_IS_ENABLED") == "true"
    assert proj.get("OPTION_XBUNDLER_HOOK_FIND_NEXT_FILE") == "true"
    assert proj.get("OPTION_XBUNDLER_IS_SUPPORT_GETPRIVATEPROFILE") == "true"
    assert proj.get("OPTION_XBUNDLER_MAXIMIZE_SPEED") == "false"
    for key in tmd.ALL_PROTECTION_KEYS:
        assert proj.get(key) == tmd.off_value(key), key


def test_render_bundled_maximize_speed_variant():
    proj = tmd.render(
        BASELINE, variant="xbundler_maximize_speed_on",
        input_file="i", output_file="o", bundled=True,
    )
    assert proj.get("OPTION_XBUNDLER_MAXIMIZE_SPEED") == "true"
    assert proj.get("OPTION_XBUNDLER_HOOK_FIND_NEXT_FILE") == "false"


def test_render_bundled_all_on_sets_protection_and_xbundler():
    proj = tmd.render(
        BASELINE, variant="all_on",
        input_file="i", output_file="o", bundled=True,
    )
    for key in tmd.ALL_PROTECTION_KEYS:
        assert proj.get(key) == tmd.on_value(key), key
    for key in tmd.ALL_XBUNDLER_KEYS:
        assert proj.get(key) == "true", key


def test_render_plain_never_sets_xbundler_options():
    proj = tmd.render(
        BASELINE, variant="all_on",
        input_file="i", output_file="o", bundled=False,
    )
    assert proj.get("OPTION_XBUNDLER_IS_ENABLED") == "false"
    for key in tmd.ALL_XBUNDLER_KEYS:
        assert proj.get(key) == "false", key


def test_speed_size_arm_kept_fixed():
    proj = tmd.render(
        BASELINE, variant="all_on",
        input_file="i", output_file="o", bundled=True,
    )
    assert proj.get("OPTION_PROTECTION_IS_SPEED_OVER_PROTECTION") == "true"
    assert proj.get("OPTION_PROTECTION_IS_SIZE_OVER_PROTECTION") == "false"
    assert proj.get("OPTION_PROTECTION_IS_OPTIMIZE_WINDOWS_ARM") == "true"


def test_roundtrip_parse_dumps_stable():
    proj = load()
    text = proj.dumps()
    reparsed = tmd.TmdProject.parse(text)
    assert reparsed.as_dict() == proj.as_dict()


def test_render_full_cell():
    proj = tmd.render(
        BASELINE,
        variant="api_wrapper_on",
        input_file=r"C:\in\cli.exe",
        output_file=r"C:\out\api_wrapper_on.exe",
        bundled=True,
    )
    assert proj.get("OPTION_PROTECTION_IS_API_WRAPPER_ENABLED") == "true"
    assert proj.get("INPUT_FILE_NAME") == r"C:\in\cli.exe"
    assert proj.get("OPTION_XBUNDLER_IS_ENABLED") == "true"
    assert proj.dumps().startswith("[SECURE_ENGINE]")
