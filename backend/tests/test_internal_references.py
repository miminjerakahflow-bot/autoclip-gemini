"""Static guards for two bug classes that no other test reached.

* A router that registers the same ``METHOD path`` twice: FastAPI serves the first
  registration, so a stale handler silently shadows the working one
  (``POST /settings/paths/data-directory`` imported functions that never existed and
  answered 500 while the correct handler below it was unreachable).
* ``from backend.x import name`` inside a function body, where ``name`` does not exist.
  Such imports only fail when that code path runs, so they hide behind ``except Exception``
  or a rarely used endpoint.

Both checks read the source with ``ast``; no application dependency is imported.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.stdlib_only

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
HTTP_METHODS = {"get", "post", "put", "delete", "patch", "websocket"}


def _sources():
    for path in sorted(BACKEND.rglob("*.py")):
        if "tests" in path.relative_to(BACKEND).parts:
            continue
        yield path, ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_no_router_registers_the_same_method_and_path_twice():
    duplicates = []
    for path, tree in _sources():
        seen = {}
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for deco in node.decorator_list:
                if (isinstance(deco, ast.Call) and isinstance(deco.func, ast.Attribute)
                        and deco.func.attr in HTTP_METHODS and deco.args
                        and isinstance(deco.args[0], ast.Constant)):
                    key = (deco.func.value.id if isinstance(deco.func.value, ast.Name) else "?",
                           deco.func.attr.upper(), deco.args[0].value)
                    if key in seen:
                        duplicates.append(f"{path.relative_to(ROOT)}: {key[1]} {key[2]} "
                                          f"(lines {seen[key]} and {node.lineno})")
                    seen.setdefault(key, node.lineno)
    assert not duplicates, "shadowed routes:\n" + "\n".join(duplicates)


def _module_file(dotted: str):
    base = ROOT.joinpath(*dotted.split("."))
    if base.with_suffix(".py").exists():
        return base.with_suffix(".py")
    if (base / "__init__.py").exists():
        return base / "__init__.py"
    return None


def _top_level_names(path: Path):
    """Names a module defines at import time; ``None`` when it resolves names dynamically."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    dynamic = False

    def collect(body):
        nonlocal dynamic
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
                dynamic = dynamic or node.name == "__getattr__"  # PEP 562 lazy exports
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    names.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
            elif isinstance(node, ast.Import):
                names.update((a.asname or a.name).split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        dynamic = True
                    else:
                        names.add(alias.asname or alias.name)
            elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                for field in ("body", "orelse", "finalbody"):
                    collect(getattr(node, field, None) or [])
                for handler in getattr(node, "handlers", None) or []:
                    collect(handler.body)

    collect(tree.body)
    if path.name == "__init__.py":  # ``from package import submodule``
        names.update(p.stem for p in path.parent.iterdir()
                     if p.suffix == ".py" or (p / "__init__.py").exists())
    return None if dynamic else names


def test_internal_imports_resolve_to_existing_modules_and_names():
    broken = []
    for path, tree in _sources():
        package = list(path.relative_to(ROOT).with_suffix("").parts[:-1])
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom):
                continue
            if node.level:
                if node.level - 1 > len(package):  # ``..`` that climbs above the top-level package
                    broken.append(f"{path.relative_to(ROOT)}:{node.lineno}: relative import beyond top-level")
                    continue
                parts = package[:len(package) - (node.level - 1)] + ([node.module] if node.module else [])
                dotted = ".".join(parts)
            else:
                dotted = node.module or ""
                if dotted.split(".")[0] != "backend":
                    continue
            target = _module_file(dotted)
            if target is None:
                broken.append(f"{path.relative_to(ROOT)}:{node.lineno}: no module {dotted}")
                continue
            names = _top_level_names(target)
            if names is None:
                continue
            for alias in node.names:
                if alias.name != "*" and alias.name not in names and _module_file(f"{dotted}.{alias.name}") is None:
                    broken.append(f"{path.relative_to(ROOT)}:{node.lineno}: {dotted} has no {alias.name}")
    assert not broken, "unresolvable internal imports:\n" + "\n".join(broken)
