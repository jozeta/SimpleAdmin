"""Shared helpers for the test suite."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build  # noqa: E402


def load_built_python() -> types.ModuleType:
    """Assemble the Python script in memory and exec it as module ``simpleadmin``.

    Nothing starts on import: the server only runs under ``__main__``. On Windows the whole
    module is skipped: the macOS/Linux server needs ``pwd`` and ``grp``, which Windows lacks.
    """
    if sys.platform == "win32":
        raise unittest.SkipTest("the macOS/Linux server doesn't run on Windows")
    source = build.assemble_python(ROOT)
    module = types.ModuleType("simpleadmin")
    module.__file__ = str(ROOT / "dist" / "simpleadmin.py")
    previous = sys.modules.get("simpleadmin")
    sys.modules["simpleadmin"] = module
    try:
        exec(compile(source, module.__file__, "exec"), module.__dict__)
    finally:
        if previous is None:
            del sys.modules["simpleadmin"]
        else:
            sys.modules["simpleadmin"] = previous
    return module
