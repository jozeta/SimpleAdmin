#!/usr/bin/env python3
"""Assemble dist/simpleadmin.py and dist/simpleadmin.ps1 from src/ and vendor/, and
dist/SHA256SUMS with their SHA-256 checksums.

Usage: python3 build.py [--check]
  --check   build in memory and exit 1 if dist/ differs (nothing is written)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json",
    ".woff2": "font/woff2",
}
# Vendored files that are documentation, not served assets.
NOT_SERVED = {"VERSION", "CHANGELOG.md", "LICENSE", "PATCHES.md"}
CHUNK = 76


def _version(root: Path) -> str:
    return (root / "VERSION").read_text(encoding="utf-8").strip()


def _parts(root: Path, folder: str, suffix: str) -> list[Path]:
    return sorted((root / "src" / folder).glob(f"*{suffix}"))


def _template(root: Path, name: str) -> str:
    return (root / "src" / "templates" / name).read_text(encoding="utf-8")


def collect_assets(root: Path) -> dict[str, tuple[str, bytes]]:
    """URL path -> (content type, bytes) for src/ui/** and vendor/**."""
    assets: dict[str, tuple[str, bytes]] = {}
    for base in (root / "src" / "ui", root / "vendor"):
        if not base.is_dir():
            continue
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = path.relative_to(base).as_posix()
            if path.name.startswith(".") or path.name in NOT_SERVED:
                continue
            ctype = CONTENT_TYPES.get(path.suffix.lower())
            if ctype is None:
                raise ValueError(f"unknown asset type: {path.relative_to(root)}")
            if base.name == "ui" and rel == "index.html":
                url = "/"
            elif base.name == "ui":
                url = f"/assets/{rel}"
            else:
                url = f"/assets/vendor/{rel}"
            assets[url] = (ctype, path.read_bytes())
    return assets


def _chunks(data: bytes) -> list[str]:
    text = base64.b64encode(data).decode("ascii")
    return [text[i : i + CHUNK] for i in range(0, len(text), CHUNK)] or [""]


def _py_assets(assets: dict[str, tuple[str, bytes]]) -> str:
    lines = ["ASSETS = {"]
    for url, (ctype, data) in assets.items():
        lines.append(f"    {url!r}: (")
        lines.append(f"        {ctype!r},")
        lines.append("        base64.b64decode(")
        lines.extend(f'            "{c}"' for c in _chunks(data))
        lines.append("        ),")
        lines.append("    ),")
    lines.append("}")
    return "\n".join(lines)


def _ps_assets(assets: dict[str, tuple[str, bytes]]) -> str:
    """Each asset's base64 is a here-string; the script strips the newlines when decoding."""
    lines = ["$SaAssets = @{"]
    for url, (ctype, data) in assets.items():
        for value in (url, ctype):
            if "'" in value:
                raise ValueError(f"a ' in an asset path or type cannot go in PowerShell: {value}")
        lines.append(f"    '{url}' = @{{")
        lines.append(f"        Type = '{ctype}'")
        lines.append("        Base64 = @'")
        lines.extend(_chunks(data))
        lines.append("'@")
        lines.append("    }")
    lines.append("}")
    return "\n".join(lines)


def _join(head: str, parts: list[Path]) -> str:
    chunks = [head.rstrip("\n") + "\n"]
    chunks += [p.read_text(encoding="utf-8").rstrip("\n") + "\n" for p in parts]
    return "\n".join(chunks)


def _fill(text: str, marker: str, value: str) -> str:
    token = f"# @@{marker}@@"
    if token not in text:
        raise ValueError(f"marker {token} missing from sources")
    return text.replace(token, value, 1)


def assemble_python(root: Path) -> str:
    out = _join(_template(root, "head.py"), _parts(root, "py", ".py"))
    out = out.replace("@@VERSION@@", _version(root))
    return _fill(out, "ASSETS", _py_assets(collect_assets(root)))


def assemble_powershell(root: Path) -> str:
    cs_parts = _parts(root, "cs", ".cs")
    core = []
    for part in cs_parts:
        text = part.read_text(encoding="utf-8")
        if any(line.startswith("'@") for line in text.splitlines()):
            raise ValueError(f"{part.name}: a line starting with '@ would end the here-string")
        core.append(text.rstrip("\n"))
    here = "$SaCoreSource = @'\n" + "\n\n".join(core) + ("\n" if core else "") + "'@"

    out = _join(_template(root, "head.ps1"), _parts(root, "ps", ".ps1"))
    out = out.replace("@@VERSION@@", _version(root))
    out = _fill(out, "ASSETS", _ps_assets(collect_assets(root)))
    out = _fill(out, "CORE", here)
    try:
        out.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError(f"PowerShell output must be ASCII: {exc}") from exc
    return out


def checksums(files: dict[Path, str]) -> str:
    """SHA256SUMS for the built files, in sha256sum's format (hash, two spaces, name), so that
    `shasum -a 256 -c SHA256SUMS` checks a download before its settings are edited."""
    return "".join(
        f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {path.name}\n"
        for path, text in files.items()
    )


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the single-file SimpleAdmin scripts.")
    parser.add_argument("--check", action="store_true", help="exit 1 if dist/ is out of date")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    root = root or ROOT
    targets = {
        root / "dist" / "simpleadmin.py": assemble_python(root),
        root / "dist" / "simpleadmin.ps1": assemble_powershell(root),
    }
    targets[root / "dist" / "SHA256SUMS"] = checksums(targets)
    if args.check:
        stale = [
            p.name
            for p, text in targets.items()
            if not p.exists() or p.read_bytes() != text.encode("utf-8")
        ]
        if stale:
            print(f"dist is out of date: {', '.join(stale)} (run python3 build.py)")
            return 1
        return 0
    for path, text in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        print(f"wrote {path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
