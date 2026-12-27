"""Create and verify an immutable, allow-listed public source distribution (no git writes)."""

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
NAME = "customer-retention-intelligence"
VERSION = "v0.2.0-rc.1"
MANIFEST = "release-manifest.json"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory():
    names = (ROOT / "public-files.txt").read_text().splitlines()
    if len(names) != len(set(names)) or any(
        not re.fullmatch(r"[.\w/-]+", n) or n.startswith("/") or ".." in n.split("/") for n in names
    ):
        raise ValueError("Invalid source inventory")
    return sorted(names)


def build(store: Path, version: str) -> Path:
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-rc\.\d+)?", version):
        raise ValueError("Invalid version")
    store.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in inventory():
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Unexpected file: {name}")
        data = path.read_bytes()
        if path.suffix != ".png":
            text = data.decode("utf8")
            text = text.replace("\r\n", "\n")
            # Never include user-specific local paths, private keys or common live credentials.
            if re.search(
                r"(?i)(?:[A-Z]:[\\/](?:Users|Documents and Settings)[\\/]|/(?:Users|home)/[^/\s]+/|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16})",
                text,
            ):
                raise ValueError(f"Private material in {name}")
            data = (text.replace("\n", "\r\n") if path.suffix == ".csv" else text).encode()
        files[name] = data
    files[MANIFEST] = (
        json.dumps({"version": version, "sha256": {k: sha(v) for k, v in files.items()}}, indent=2)
        + "\n"
    ).encode()
    target = store / version
    with TemporaryDirectory(dir=store) as tmp:
        stage = Path(tmp) / "snapshot"
        project = stage / NAME
        project.mkdir(parents=True)
        archive = stage / (NAME + ".zip")
        with ZipFile(archive, "w") as z:
            for k, v in files.items():
                path = project / k
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(v)
                entry = ZipInfo(NAME + "/" + k)
                entry.compress_type = ZIP_DEFLATED
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, v)
        verify(stage, version)
        if target.exists():
            verify(target, version)
            if archive.read_bytes() != (target / archive.name).read_bytes():
                raise ValueError("Version exists with different content; bump the version")
        else:
            stage.rename(target)
    return target


def verify(snapshot: Path, version: str) -> str:
    project = snapshot / NAME
    archive = snapshot / (NAME + ".zip")
    with ZipFile(archive) as z:
        manifest = json.loads(z.read(NAME + "/" + MANIFEST))
        names = set(inventory())
        if set(manifest["sha256"]) != names or manifest["version"] != version:
            raise ValueError("Unexpected manifest")
        names.add(MANIFEST)
        actual = {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
        if (
            actual != names
            or len(z.namelist()) != len(names)
            or set(z.namelist()) != {NAME + "/" + n for n in names}
        ):
            raise ValueError("Unexpected payload")
        for n in names:
            data = z.read(NAME + "/" + n)
            if (project / n).read_bytes() != data or (
                n != MANIFEST and sha(data) != manifest["sha256"][n]
            ):
                raise ValueError(f"Checksum mismatch: {n}")
    return sha(archive.read_bytes())


def activate(store, version):
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-rc\.\d+)?", version):
        raise ValueError("Invalid version")
    digest = verify(store / version, version)
    with NamedTemporaryFile(mode="w", dir=store, delete=False) as f:
        json.dump({"version": version, "archive_sha256": digest}, f)
    os.replace(f.name, store / "current.json")
    return digest


def export_zip(source: Path, folder: Path):
    target = folder / source.name
    if target.exists() and sha(target.read_bytes()) != sha(source.read_bytes()):
        raise FileExistsError("Refusing to overwrite an unrelated archive")
    with NamedTemporaryFile(dir=folder, delete=False) as f:
        with source.open("rb") as src:
            shutil.copyfileobj(src, f)
    os.replace(f.name, target)
    if sha(target.read_bytes()) != sha(source.read_bytes()):
        raise ValueError("Export verification failed")
    return target.resolve()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", default=VERSION)
    p.add_argument("--activate-only", action="store_true")
    p.add_argument("--export-to", type=Path)
    args = p.parse_args()
    store = ROOT / "data/releases"
    if not args.activate_only:
        build(store, args.version)
    print(activate(store, args.version))
    print((store / args.version / NAME).resolve())
    if args.export_to:
        print(export_zip(store / args.version / (NAME + ".zip"), args.export_to))
