"""Build a map of which function calls which. Code is read, never run."""
import ast
import io
import warnings
import zipfile
from pathlib import PurePosixPath

MAX_FILES, MAX_BYTES = 2000, 20 * 1024 * 1024
# Names like .get() or .append() usually belong to built-in types, so don't guess.
COMMON = set(dir(dict)) | set(dir(list)) | set(dir(str)) | set(dir(set)) | {"read", "write", "close", "send", "open"}
SKIP = {".venv", "venv", "site-packages", "node_modules", "__pycache__"}


def read_zip(data: bytes) -> dict[str, str]:
    """Return {path: source} for the Python files, without unpacking to disk."""
    files, total = {}, 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                path = PurePosixPath(info.filename)
                if path.suffix != ".py" or SKIP & set(path.parts) or path.name.startswith("._"):
                    continue
                total += info.file_size
                if len(files) >= MAX_FILES or total > MAX_BYTES:
                    raise ValueError("That project is too large (limit: 2,000 Python files or 20 MB).")
                files[str(path)] = archive.read(info).decode("utf-8", errors="replace")
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
        raise ValueError("That file isn’t a ZIP I can read. Is it password protected?")
    if not files:
        raise ValueError("No Python files found in that ZIP.")
    return files


def module_name(path: str) -> str:
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports_of(tree, module: str, is_package: bool) -> dict[str, str]:
    """Map each imported short name to its full dotted name."""
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                names[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = module.split(".")
                keep = len(parts) - node.level + (1 if is_package else 0)
                base = ".".join(parts[:max(keep, 0)] + ([base] if base else []))
            for a in node.names:
                names[a.asname or a.name] = f"{base}.{a.name}".strip(".")
    return names


def calls_in(node):
    """Calls written directly in this function, not inside a nested one."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(child, ast.Call):
            yield child
        yield from calls_in(child)


def dotted(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else ""
    return ""


def build_map(files: dict[str, str]) -> dict:
    functions, classes, imports, skipped = {}, set(), {}, []

    def collect(node, path, module, scope, owner):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                classes.add(f"{scope}.{child.name}")
                collect(child, path, module, f"{scope}.{child.name}", f"{scope}.{child.name}")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = f"{scope}.{child.name}"
                functions[name] = {"path": path, "line": child.lineno, "short": child.name,
                                   "module": module, "owner": owner, "node": child}
                collect(child, path, module, name, owner)
            else:
                collect(child, path, module, scope, owner)

    for path, source in files.items():
        module = module_name(path) or "root"
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(source)
            imports[module] = imports_of(tree, module, path.endswith("__init__.py"))
            collect(tree, path, module, module, None)
        except (SyntaxError, ValueError, RecursionError):
            skipped.append(path)

    # "src/pkg/mod.py" is imported as "pkg.mod", so allow shorter endings.
    aliases = {}
    for name in [*functions, *classes, *imports]:
        parts = name.split(".")
        for i in range(1, len(parts)):
            aliases.setdefault(".".join(parts[i:]), set()).add(name)
    by_short = {}
    for name, f in functions.items():
        by_short.setdefault(f["short"], []).append(name)

    def find(target: str, depth: int = 0):
        options = aliases.get(target, set())
        if target not in functions and target not in classes and target not in imports and len(options) == 1:
            target = next(iter(options))
        if target in functions:
            return target
        if target in classes:
            init = f"{target}.__init__"
            return init if init in functions else None
        # follow a re-export such as "from .api import get" in __init__.py
        parent, _, last = target.rpartition(".")
        parent_options = aliases.get(parent, set())
        if parent not in imports and len(parent_options) == 1:
            parent = next(iter(parent_options))
        if depth < 3 and last in imports.get(parent, {}):
            return find(imports[parent][last], depth + 1)
        return None

    edges = {}
    for name, f in functions.items():
        known = imports[f["module"]]
        for call in calls_in(f["node"]):
            text = dotted(call.func)
            last = call.func.attr if isinstance(call.func, ast.Attribute) else text
            head, _, rest = text.partition(".")
            target, sure = None, True
            if text and not rest:
                target = find(f"{name}.{text}") or find(f"{f['module']}.{text}")
                if not target and text in known:
                    target = find(known[text])
            elif head in ("self", "cls") and f["owner"] and "." not in rest:
                target = find(f"{f['owner']}.{rest}")
            elif head in known:
                target = find(f"{known[head]}.{rest}")
            elif text:
                target = find(f"{f['module']}.{text}")
            if not target and last and last not in COMMON and len(by_short.get(last, [])) == 1:
                target, sure = by_short[last][0], False
            if target and target != name:
                key = (name, target)
                if key not in edges or (sure and not edges[key]["sure"]):
                    edges[key] = {"line": call.lineno, "sure": sure}
    for f in functions.values():
        del f["node"]
    return {"functions": functions, "edges": edges, "skipped": skipped, "files": len(files)}


def affected(codemap: dict, name: str, depth: int = 3) -> dict[str, int]:
    """Functions that call this one, directly or through others: {name: steps away}."""
    seen, frontier = {}, {name}
    for step in range(1, depth + 1):
        frontier = {a for a, b in codemap["edges"] if b in frontier and a != name and a not in seen}
        seen.update(dict.fromkeys(frontier, step))
    return seen
