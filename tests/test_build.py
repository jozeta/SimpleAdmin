from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import build
from tests.helpers import ROOT, load_built_python

START = "# ---- SimpleAdmin settings ----"
END = "# ---- end of settings ----"


def _block(text: str) -> str:
    return text[text.index(START) : text.index(END)]


def _copy_project(dest: Path) -> None:
    for name in ("src", "vendor"):
        shutil.copytree(ROOT / name, dest / name)
    shutil.copy(ROOT / "VERSION", dest / "VERSION")


class BuildTests(unittest.TestCase):
    def test_python_output_starts_with_config_block(self) -> None:
        out = build.assemble_python(ROOT)
        self.assertEqual(out.splitlines()[0], "#!/usr/bin/env python3")
        self.assertIn(START, out)
        self.assertIn(END, out)
        before_import = out.split("\nimport ")[0].split("\nfrom ")[0]
        self.assertIn(END, before_import)
        block = _block(out)
        self.assertIn('PASSWORD = ""', block)
        self.assertIn("ALLOW_EMPTY_PASSWORD = False", block)
        self.assertLess(block.index('PASSWORD = ""'), block.index("ALLOW_EMPTY_PASSWORD = False"))
        self.assertIn("won't start with an empty password", block)
        self.assertIn("PORT = 8443", block)

    def test_powershell_config_uses_single_quotes(self) -> None:
        block = _block(build.assemble_powershell(ROOT))
        self.assertIn("$PASSWORD = ''", block)
        self.assertIn("$ALLOW_EMPTY_PASSWORD = $false", block)
        self.assertIn("won't start with an empty password", block)
        self.assertIn("double any '", block)

    def test_version_embedded(self) -> None:
        version = (ROOT / "VERSION").read_text().strip()
        self.assertEqual(load_built_python().__version__, version)
        self.assertIn(f"$SaVersion = '{version}'", build.assemble_powershell(ROOT))

    def test_assets_include_index_and_vendor(self) -> None:
        assets = load_built_python().ASSETS
        self.assertEqual(assets["/"][0], "text/html; charset=utf-8")
        self.assertIn("/assets/vendor/lada-glass/2.6.0/lada-glass.css", assets)
        self.assertIsInstance(assets["/"][1], bytes)

    def test_vendored_xterm_has_no_inline_styles(self) -> None:
        # The CSP is style-src 'self': the vendored xterm is patched (see its PATCHES.md).
        js = (ROOT / "vendor" / "xterm-6.0.0" / "xterm.js").read_text(encoding="utf-8")
        self.assertNotIn('createElement("style")', js)
        self.assertNotIn('setAttribute("style"', js)
        self.assertEqual(js.count("__saStyle("), 4)  # the helper and its three uses
        assets = build.collect_assets(ROOT)
        self.assertIn("/assets/vendor/xterm-6.0.0/xterm.js", assets)
        self.assertIn("/assets/vendor/xterm-6.0.0/addon-fit.js", assets)
        self.assertIn("/assets/vendor/xterm-6.0.0/xterm.css", assets)
        self.assertFalse(any(u.endswith(("/LICENSE", "/PATCHES.md")) for u in assets))

    def test_powershell_here_string_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _copy_project(root)
            (root / "src" / "cs").mkdir(exist_ok=True)
            (root / "src" / "cs" / "10-bad.cs").write_text("class A {}\n'@\n")
            with self.assertRaises(ValueError):
                build.assemble_powershell(root)

    def test_powershell_assets_are_here_strings(self) -> None:
        out = build.assemble_powershell(ROOT)
        count = len(build.collect_assets(ROOT))
        self.assertEqual(out.count("Base64 = @'\n"), count)
        self.assertIsNone(re.search(r"'\s*\+\s*$", out, re.M))
        for line in out.splitlines():
            self.assertLessEqual(len(line), 200)

    def test_quote_in_asset_path_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _copy_project(root)
            (root / "src" / "ui" / "it's.css").write_text("a{}")
            with self.assertRaises(ValueError):
                build.assemble_powershell(root)

    def test_unknown_extension_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _copy_project(root)
            (root / "src" / "ui" / "x.bin").write_bytes(b"x")
            with self.assertRaises(ValueError):
                build.assemble_python(root)

    def test_check_detects_stale_dist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _copy_project(root)
            self.assertEqual(build.main([], root=root), 0)
            self.assertEqual(build.main(["--check"], root=root), 0)
            (root / "dist" / "simpleadmin.py").write_text("# edited\n")
            self.assertEqual(build.main(["--check"], root=root), 1)

    def test_checksums_file(self) -> None:
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _copy_project(root)
            self.assertEqual(build.main([], root=root), 0)
            dist = root / "dist"
            lines = (dist / "SHA256SUMS").read_text().splitlines()
            want = [
                f"{hashlib.sha256((dist / name).read_bytes()).hexdigest()}  {name}"
                for name in ("simpleadmin.py", "simpleadmin.ps1")
            ]
            self.assertEqual(lines, want)
            self.assertTrue((dist / "SHA256SUMS").read_bytes().endswith(b"\n"))
            self.assertNotIn(b"\r", (dist / "SHA256SUMS").read_bytes())
            (dist / "SHA256SUMS").write_text("0" * 64 + "  simpleadmin.py\n")
            self.assertEqual(build.main(["--check"], root=root), 1)
            (dist / "SHA256SUMS").unlink()
            self.assertEqual(build.main(["--check"], root=root), 1)

    def test_committed_checksums_match_dist(self) -> None:
        import hashlib
        dist = ROOT / "dist"
        for line in (dist / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((dist / name).read_bytes()).hexdigest(), digest, name)

    @unittest.skipIf(sys.platform == "win32", "the macOS/Linux server needs pwd and grp")
    def test_cli_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "simpleadmin.py"
            script.write_text(build.assemble_python(ROOT), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(script), "--version"],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), (ROOT / "VERSION").read_text().strip())


if __name__ == "__main__":
    unittest.main()


class PartNamesTests(unittest.TestCase):
    """The parts are joined into one namespace: a top-level name defined in two parts would let
    the later one silently replace the earlier."""

    def test_no_top_level_name_is_defined_twice(self):
        seen = {}
        clashes = []
        for part in sorted((ROOT / "src" / "py").glob("*.py")):
            for m in re.finditer(r"^(?:def|class) ([A-Za-z_]\w*)", part.read_text(), re.M):
                name = m.group(1)
                if name in seen and seen[name] != part.name:
                    clashes.append(f"{name}: {seen[name]} and {part.name}")
                seen.setdefault(name, part.name)
        self.assertEqual(clashes, [])


class SharedNamespaceTests(unittest.TestCase):
    """build.py joins src/py/NN-*.py into one module: a name defined twice silently replaces
    the first one, and every caller of the first then gets the second."""

    def test_no_part_redefines_another_parts_top_level_name(self):
        import ast
        seen = {}
        for part in sorted((ROOT / "src" / "py").glob("*.py")):
            for node in ast.parse(part.read_text(encoding="utf-8")).body:
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    names = [node.name]
                elif isinstance(node, ast.Assign):
                    names = [t.id for t in node.targets if isinstance(t, ast.Name)]
                else:
                    continue
                for name in names:
                    if name in seen and seen[name] != part.name:
                        self.fail(f"{name} is defined in {seen[name]} and {part.name}")
                    seen.setdefault(name, part.name)
