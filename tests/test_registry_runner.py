from pathlib import Path

import pytest

from tools.protect import registry, runner

SAMPLE = {
    "versions": [
        {"label": "3.1.8.0", "install_dir": r"C:\th\v3.1.8.0"},
        {"label": "3.2.4", "install_dir": r"C:\th\v3.2.4"},
    ]
}


def test_parse_registry_order_and_labels():
    reg = registry.parse_registry(SAMPLE)
    assert list(reg.keys()) == ["3.1.8.0", "3.2.4"]
    assert reg["3.2.4"].install_dir == Path(r"C:\th\v3.2.4")


def test_protector_selection_by_arch():
    reg = registry.parse_registry(SAMPLE)
    v = reg["3.2.4"]
    assert v.protector("x86").name == "Themida.exe"
    assert v.protector("x64").name == "Themida64.exe"
    assert v.protector("x64") == Path(r"C:\th\v3.2.4") / "Themida64.exe"


def test_protector_unknown_arch_raises():
    reg = registry.parse_registry(SAMPLE)
    with pytest.raises(ValueError):
        reg["3.2.4"].protector("arm64")


def test_empty_registry_raises():
    with pytest.raises(ValueError):
        registry.parse_registry({"versions": []})


def test_build_command_format():
    cmd = runner.build_command(Path(r"C:\th\Themida64.exe"), Path(r"C:\tmp\v.tmd"))
    assert cmd == [r"C:\th\Themida64.exe", "/protect", r"C:\tmp\v.tmd"]


def test_run_protect_success(tmp_path):
    out = tmp_path / "baseline.exe"
    out.write_bytes(b"MZ")

    class FakeProc:
        returncode = 0
        stdout = "done"
        stderr = ""

    captured = {}

    def fake_runner(cmd, **kwargs):
        captured["cmd"] = cmd
        return FakeProc()

    res = runner.run_protect(
        Path(r"C:\th\Themida64.exe"),
        tmp_path / "v.tmd",
        out,
        runner=fake_runner,
    )
    assert res.ok
    assert res.returncode == 0
    assert res.output_exists
    assert captured["cmd"][1] == "/protect"


def test_run_protect_missing_output_is_not_ok(tmp_path):
    class FakeProc:
        returncode = 0
        stdout = ""
        stderr = ""

    res = runner.run_protect(
        Path(r"C:\th\Themida64.exe"),
        tmp_path / "v.tmd",
        tmp_path / "missing.exe",
        runner=lambda cmd, **kw: FakeProc(),
    )
    assert not res.ok
    assert not res.output_exists


def test_run_protect_nonzero_returncode(tmp_path):
    out = tmp_path / "o.exe"
    out.write_bytes(b"MZ")

    class FakeProc:
        returncode = 1
        stdout = ""
        stderr = "boom"

    res = runner.run_protect(
        Path(r"C:\th\Themida.exe"),
        tmp_path / "v.tmd",
        out,
        runner=lambda cmd, **kw: FakeProc(),
    )
    assert not res.ok
    assert res.returncode == 1
    assert res.stderr == "boom"
