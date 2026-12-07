from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path
from typing import Literal, 

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAP_FILE = Path(os.getenv("CODEMAP_FILE", str(PROJECT_ROOT / ".codemap" / "codemap.json")))
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "build", "dist", "site-packages"}

class FileInfo(TypedDict):
    module: str
    defs: list[str]
    imports: list[list]
    doc: str
    lines: int

class CodeMap(TypedDict):
    root: str
    files: dict[str, FileInfo]
    edges: list[list[str]]

class Hit(TypedDict):
    file: str
    score: float
    via: Literal["keyword", "graph"]

class MapNotBuiltError(FileNotFoundError):
    pass

# ---------- Step 1: read every .py file and note what it defines and imports ----------

def _module_name(path: Path, root: Path) -> str:
    parts = list(path.relative_to(root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]

    return ".".join(parts)

def scan(repo: str | Path) -> tuple[Path. dict[str, FileInfo]]:
    root = Path(repo).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"{root} is not a directory")
    
    files: dict[str, FileInfo] = {}

    for p in sorted(root.rglob("*.py")):
        if SKIP_DIRS & set(p.relative_to(root).parts):
            continue
        src = p.read_text(error:"ignore")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        defs: list[str] = []
        imports: list[list] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defs.append(node.name)
            elif isinstance(node, ast.Import):
                imports += [[a.name, 0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if base:  # "from . import x" has no base, only names
                    imports.append([base, node.level])
                imports += [[(base + "." if base else "") + a.name, node.level] for a in node.names]
        files[p.relative_to(root).as_posix()] = {
            "module": _module_name(p, root),
            "defs": defs,
            "imports": imports,
            "doc": (ast.get_docstring(tree) or "").split("\n")[0][:200],
            "lines": src.count("\n") + 1,
        }
    return root, files

# ---------- Step 2: turn imports into edges between files (the "map") ----------
