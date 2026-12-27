"""Download the original UCI archive and retain provenance inside the lab."""

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ARCHIVE = DATA / "online-retail-ii.zip"
BOOK = DATA / "online-retail-ii.xlsx"
MANIFEST = ROOT / "source.json"
PAGE = "https://archive.ics.uci.edu/dataset/502/online+retail+ii"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire():
    DATA.mkdir(exist_ok=True)
    meta = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    if not ARCHIVE.exists():
        part = ARCHIVE.with_suffix(".part")
        run(
            [
                "curl.exe",
                "-fsSL",
                "--max-time",
                "300",
                "--connect-timeout",
                "25",
                "-o",
                str(part),
                URL,
            ],
            check=True,
        )
        with ZipFile(part) as archive:
            if archive.testzip() is not None:
                raise ValueError("ZIP checksum error")
        if meta and digest(part) != meta["archive_sha256"]:
            raise ValueError("UCI release changed; review before refreshing")
        part.rename(ARCHIVE)
    sha = digest(ARCHIVE)
    if meta and meta["archive_sha256"] != sha:
        raise ValueError("Unexpected archive hash")
    with ZipFile(ARCHIVE) as archive:
        (member,) = [name for name in archive.namelist() if name.lower().endswith(".xlsx")]
        if not BOOK.exists():
            with TemporaryDirectory(dir=DATA) as stage:
                candidate = Path(stage) / "workbook.xlsx"
                with archive.open(member) as src, candidate.open("xb") as out:
                    shutil.copyfileobj(src, out)
                if meta and digest(candidate) != meta["workbook_sha256"]:
                    raise ValueError("Extracted workbook does not match the manifest")
                candidate.rename(BOOK)
    book_sha = digest(BOOK)
    if meta and meta["workbook_sha256"] != book_sha:
        raise ValueError("Unexpected workbook hash")
    if not meta:
        meta = dict(
            source=PAGE,
            download=URL,
            creator="Daqing Chen",
            doi="10.24432/C5CG6D",
            license="CC BY 4.0",
            license_url="https://creativecommons.org/licenses/by/4.0/",
            captured_utc=datetime.now(timezone.utc).isoformat(),
            member=member,
            archive_sha256=sha,
            workbook_sha256=book_sha,
        )
        MANIFEST.write_text(json.dumps(meta, indent=2) + "\n")
    return meta


if __name__ == "__main__":
    from python_calamine import CalamineWorkbook

    print(json.dumps(acquire(), indent=2))
    with CalamineWorkbook.from_path(str(BOOK)) as book:
        for name in book.sheet_names:
            sheet = book.get_sheet_by_name(name)
            print(name, sheet.height - 1, next(iter(sheet.iter_rows())))
