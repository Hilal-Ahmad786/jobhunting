"""Backup and restore of your personal data (profile, tracker, inbox decisions, searches, jobs database).

SQLite files are copied with the backup API (a plain file copy can capture a half-written database).
Excluded on purpose: the logged-in browser profile (cookies), the extension token, logs and old backups.
preferences.json may contain API keys - the zip says so, keep it private.
"""
import io
import json
import shutil
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

DATA_DIR = Path("data")
SKIP_NAMES = {"extension_token.txt"}
SKIP_DIRS = {"browser_profile", "logs", "backups", "exports"}
SKIP_SUFFIXES = {".tmp", ".log", ".zip", ".lock", ".wal", ".shm"}
MANIFEST = "backup_manifest.json"


def _files(data_dir: Path) -> List[Path]:
    out = []
    for path in sorted(data_dir.rglob("*")):
        rel = path.relative_to(data_dir)
        if not path.is_file() or rel.parts[0] in SKIP_DIRS or path.name in SKIP_NAMES \
                or path.suffix in SKIP_SUFFIXES:
            continue
        out.append(path)
    return out


def _sqlite_bytes(path: Path) -> bytes:
    src = sqlite3.connect(str(path))
    memory = sqlite3.connect(":memory:")
    try:
        src.backup(memory)
        return memory.serialize()
    finally:
        memory.close()
        src.close()


def create_backup(zip_path, data_dir: Path = DATA_DIR) -> Tuple[Path, int]:
    data_dir, zip_path = Path(data_dir), Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in _files(data_dir):
            rel = path.relative_to(data_dir).as_posix()
            if path.suffix == ".db":
                try:
                    zf.writestr(rel, _sqlite_bytes(path))
                except sqlite3.Error:
                    zf.write(path, rel)
            else:
                zf.write(path, rel)
            count += 1
        zf.writestr(MANIFEST, json.dumps({
            "created": datetime.now().isoformat(timespec="seconds"), "files": count,
            "warning": "preferences.json can contain API keys - keep this file private."}, indent=2))
    return zip_path, count


def inspect_backup(zip_path) -> Dict:
    try:
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read(MANIFEST))
            names = [n for n in zf.namelist() if n != MANIFEST]
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise ValueError("This is not a Job Hunter backup file") from exc
    return {"created": manifest.get("created", "?"), "files": len(names)}


def restore_backup(zip_path, data_dir: Path = DATA_DIR) -> int:
    """Restore into data_dir after saving the current data to data/backups/pre_restore_*.zip.
    Rejects entries that would escape the data folder. The app must be restarted afterwards."""
    data_dir = Path(data_dir)
    inspect_backup(zip_path)
    create_backup(data_dir / "backups" / f"pre_restore_{datetime.now():%Y%m%d_%H%M%S}.zip", data_dir)
    root = data_dir.resolve()
    restored = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.filename == MANIFEST or info.is_dir():
                continue
            target = (data_dir / info.filename).resolve()
            if root not in target.parents:
                raise ValueError(f"Unsafe path in backup: {info.filename}")
        for info in zf.infolist():
            if info.filename == MANIFEST or info.is_dir():
                continue
            target = (data_dir / info.filename).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(target.suffix + ".restore")
            tmp.write_bytes(zf.read(info))
            tmp.replace(target)
            restored += 1
    return restored
