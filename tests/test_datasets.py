import hashlib
import io
import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from robotics_bench.datasets import Archive, load, main

SAMPLE = Archive(
    "lab",
    "trial",
    "v1",
    "data.tgz",
    3,
    hashlib.sha256(b"abc").hexdigest(),
    "https://example.com/data.tgz",
)
MANIFEST = Path(__file__).parents[1] / "manifests" / "tum.csv"


def test_real_manifest_and_offline_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    entries = load(MANIFEST)
    assert len(entries) == 2
    key = "tum_rgbd/freiburg1/freiburg1_xyz"
    assert entries[key].size_bytes == 448204271
    with patch("robotics_bench.datasets.HTTPSConnection") as net:
        for flags in ([], [key], [key, "--fetch"], ["--fetch", "--license-reviewed"]):
            monkeypatch.setattr(
                sys, "argv", ["datasets", str(MANIFEST), "--root", str(tmp_path), *flags]
            )
            if flags:
                with pytest.raises(SystemExit):
                    main()
            else:
                main()
        net.assert_not_called()


def test_invalid_manifests(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.csv"
    text = MANIFEST.read_text()
    for body in (
        "",
        text + text.splitlines()[1],
        text.replace("https:", "http:"),
        text.replace("https://", "https://user@"),
        text.replace("freiburg1_xyz.tgz", "../file"),
        text.replace("448204271", "-1"),
        text.replace("a0236d97", "zz"),
    ):
        manifest.write_text(body)
        with pytest.raises(ValueError):
            load(manifest)


def test_local_cache(tmp_path: Path) -> None:
    source = tmp_path / "data.tgz"
    source.write_bytes(b"abc")
    root = tmp_path / "cache"
    assert SAMPLE.verify(source) == source
    target = SAMPLE.install(root, source)
    source.unlink()
    assert SAMPLE.install(root) == target
    target.write_bytes(b"xyz")
    with pytest.raises(ValueError, match="SHA-256"):
        SAMPLE.install(root, fetch=True)
    assert target.read_bytes() == b"xyz"
    target.unlink()
    target.symlink_to("absent")
    with pytest.raises(ValueError, match="regular"):
        SAMPLE.install(root)


@pytest.mark.parametrize("body", [b"a", b"abcde", b"def"])
def test_failed_copy_is_not_published(tmp_path: Path, body: bytes) -> None:
    source = tmp_path / "demo"
    source.write_bytes(body)
    root = tmp_path / "cache"
    with pytest.raises(ValueError):
        SAMPLE.install(root, source)
    assert not list(root.iterdir())


def test_download_transport(tmp_path: Path) -> None:
    with patch("robotics_bench.datasets.HTTPSConnection") as net:
        connection = net.return_value
        response = connection.getresponse.return_value.__enter__.return_value
        response.status = 302
        with pytest.raises(ValueError, match="302"):
            SAMPLE.install(tmp_path, fetch=True)
        assert not list(tmp_path.iterdir())
        response.status = 200
        response.read.side_effect = io.BytesIO(b"abc").read
        assert SAMPLE.install(tmp_path, fetch=True).read_bytes() == b"abc"
        connection.request.assert_called_with("GET", "/data.tgz")
        assert connection.close.call_count == 2
        replace(SAMPLE, sequence_id="same-bytes").install(tmp_path, fetch=True)
        assert net.call_count == 2
