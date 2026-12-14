"""Verify trusted lake manifests. Retrieval is explicit, one sequence per call."""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
from dataclasses import asdict, dataclass
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import IO, BinaryIO
from urllib.parse import urlsplit

BLOCK = 1024 * 1024


@dataclass(frozen=True)
class Archive:
    dataset: str
    sequence_id: str
    release_id: str
    relative_path: str
    size_bytes: int
    sha256: str
    source_url: str

    def __post_init__(self) -> None:
        if any(
            not re.fullmatch(r"[\w.-]+", k)
            for k in (self.dataset, self.sequence_id, self.release_id)
        ):
            raise ValueError("Invalid dataset identity")
        if self.size_bytes <= 0 or not re.fullmatch("[a-f0-9]{64}", self.sha256):
            raise ValueError("Expected positive length and lowercase SHA-256")
        path = Path(self.relative_path)
        if not path.parts or path.is_absolute() or ".." in path.parts:
            raise ValueError("Expected relative archive path")
        url = urlsplit(self.source_url)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.query
            or url.fragment
        ):
            raise ValueError("Use a public HTTPS URL without credentials or query parameters")

    @property
    def key(self) -> str:
        return "/".join((self.dataset, self.release_id, self.sequence_id))

    def check(self, source: BinaryIO, dest: IO[bytes] | None = None) -> None:
        digest = hashlib.sha256()
        remaining = self.size_bytes
        while remaining:
            chunk = source.read(min(remaining, BLOCK))
            if not chunk:
                raise ValueError("Short archive")
            digest.update(chunk)
            if dest is not None:
                dest.write(chunk)
            remaining -= len(chunk)
        if source.read(1):
            raise ValueError("Oversized archive")
        if digest.hexdigest() != self.sha256:
            raise ValueError("SHA-256 mismatch")

    def verify(self, path: Path) -> Path:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular archive file")
        with path.open("rb") as stream:
            self.check(stream)
        return path

    def install(self, root: Path, local: Path | None = None, *, fetch: bool = False) -> Path:
        """Atomically cache verified bytes. Never overwrite an existing entry."""
        target = root / self.sha256
        if target.exists() or target.is_symlink():
            return self.verify(target)
        if local is None and not fetch:
            raise ValueError("Cache miss, supply a local path or opt into retrieval")
        root.mkdir(exist_ok=True, parents=True)
        if shutil.disk_usage(root).free < self.size_bytes:
            raise OSError("Insufficient space for archive")
        with NamedTemporaryFile(dir=root) as tmp:
            if local is not None:
                if local.is_symlink() or not local.is_file():
                    raise ValueError("Expected regular archive file")
                with local.open("rb") as stream:
                    self.check(stream, tmp.file)
            else:
                self._download(tmp.file)
            tmp.flush()
            try:
                os.link(tmp.name, target)
            except FileExistsError:
                return self.verify(target)
        return target

    def _download(self, dest: IO[bytes]) -> None:
        url = urlsplit(self.source_url)
        connection = HTTPSConnection(url.netloc, timeout=30)
        try:
            connection.request("GET", url.path)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise ValueError(
                        f"HTTP {response.status}, redirects and partial transfers disabled"
                    )
                self.check(response, dest)
        finally:
            connection.close()


def load(path: Path) -> dict[str, Archive]:
    entries: dict[str, Archive] = {}
    with path.open(newline="", encoding="utf-8") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != list(Archive.__annotations__):
            raise ValueError("Invalid archive manifest header")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError("Malformed archive row")
            item = Archive(
                row["dataset"],
                row["sequence_id"],
                row["release_id"],
                row["relative_path"],
                int(row["size_bytes"]),
                row["sha256"],
                row["source_url"],
            )
            if item.key in entries:
                raise ValueError(f"Repeated archive {item.key}")
            entries[item.key] = item
    if not entries:
        raise ValueError("Empty manifest")
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("key", nargs="?")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify", type=Path, metavar="FILE")
    action.add_argument("--cache", type=Path, metavar="FILE")
    action.add_argument("--fetch", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("data/sha256"))
    parser.add_argument("--license-reviewed", action="store_true")
    args = parser.parse_args()
    try:
        entries = load(args.manifest)
        if not args.key:
            if args.fetch or args.cache or args.verify:
                parser.error("Specify one dataset/release/sequence")
            for key, item in entries.items():
                print(json.dumps(dict(key=key, **asdict(item))))
            return
        if args.key not in entries:
            parser.error("Unknown dataset/release/sequence")
        archive = entries[args.key]
        if args.fetch and not args.license_reviewed:
            parser.error("Review the dataset terms before using --fetch --license-reviewed")
        path = (
            archive.verify(args.verify)
            if args.verify
            else archive.install(args.root, args.cache, fetch=args.fetch)
        )
        print(json.dumps(dict(key=archive.key, sha256=archive.sha256, verified=str(path))))
    except (ValueError, OSError, csv.Error, HTTPException) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
