"""Read local sources and verify fetched bytes against the corpus manifest."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re


def source_lines(raw):
    lines = raw.decode("utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    return tuple(lines)


@dataclass(frozen=True)
class FetchedSource:
    name: str
    sha256: str
    lines: tuple[str, ...]


class FetchError(ValueError):
    def __init__(self, name, reason, digest=None):
        self.digest = digest
        super().__init__(f"{name}: {reason}")


class Corpus:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.hashes = {}
        for line in (self.directory / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
            entry = re.fullmatch(r"([a-f0-9]{64})  ([\w.-]+\.txt)", line)
            if entry is None:
                raise ValueError(f"Invalid manifest entry: {line!r}")
            digest, name = entry.groups()
            if name in self.hashes:
                raise ValueError(f"Duplicate manifest entry: {name}")
            self.hashes[name] = digest
        if not self.hashes:
            raise ValueError("Empty corpus manifest")

    def read(self, name):
        if not isinstance(name, str) or name not in self.hashes:
            raise FetchError(name, "unsafe or unlisted source")
        path = self.directory / name
        if path.is_symlink() or not path.is_file():
            raise FetchError(name, "missing or unsafe source file")
        try:
            return path.read_bytes()
        except OSError as exc:
            raise FetchError(name, str(exc)) from exc

    def fetch(self, name):
        raw = self.read(name)
        digest = sha256(raw).hexdigest()
        if digest != self.hashes[name]:
            raise FetchError(name, "manifest hash mismatch", digest)
        try:
            return FetchedSource(name, digest, source_lines(raw))
        except UnicodeError as exc:
            raise FetchError(name, "invalid UTF-8", digest) from exc
