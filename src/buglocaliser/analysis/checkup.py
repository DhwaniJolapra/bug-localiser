"""Find possible problems without being asked. Code is read, never run."""
import ast
import json
import subprocess
import sys
import warnings
from pathlib import PurePosixPath

from buglocaliser.data.corpus import is_test
from buglocaliser.parsing.functions import split_lines

ROUTES = {"get", "post", "put", "patch", "delete", "route"}
BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.BoolOp, ast.IfExp)
RULES = "F63,F7,F82,F841,B006,B008,B023,E722,S110"


def lint(path: str, source: str, rules: str = RULES) -> list[tuple[int, str]]:
    """Ruff reads the code from memory, so nothing is written to disk."""
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--output-format=json",
         f"--select={rules}", "--config=lint.flake8-bugbear.extend-immutable-calls=['fastapi.File','fastapi.Depends','fastapi.Form','fastapi.Query']",
         "--stdin-filename=file.py", "-"],
        input=source, capture_output=True, text=True, timeout=30,
    )
    if result.returncode > 1 or (result.returncode and not result.stdout) or result.stderr.startswith("error"):
        raise RuntimeError(f"Ruff could not run: {result.stderr[:200]}")
    return [(i["location"]["row"], i["message"]) for i in json.loads(result.stdout or "[]")]


def checkup(files: dict[str, str]) -> list[dict]:
    findings = []

    def add(kind, path, line, message, lines):
        code = "\n".join(lines[max(line - 2, 0) : line + 3])
        findings.append({"kind": kind, "path": path, "line": line, "message": message, "code": code})

    for path, source in list(files.items())[:300]:
        if is_test(PurePosixPath(path)):
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            continue
        lines = split_lines(source)
        for row, message in lint(path, source):
            add("Possible mistake", path, row, message, lines)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            route = any(
                isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in ROUTES
                and d.args and isinstance(d.args[0], ast.Constant) and str(d.args[0].value).startswith("/")
                for d in node.decorator_list
            )
            inner = list(ast.walk(node))
            if route and any(isinstance(n, ast.Call) for n in inner[1:]) and not any(isinstance(n, ast.Try) for n in inner):
                add("Endpoint without error handling", path, node.lineno,
                    f"{node.name}() has no try/except. Fine if errors are handled elsewhere.", lines)
            paths = sum(isinstance(n, BRANCHES) for n in inner)
            length = node.end_lineno - node.lineno + 1
            if paths > 10 or length > 60:
                add("Hard to change safely", path, node.lineno,
                    f"{node.name}() is {length} lines long with {paths} branch points.", lines)
    return findings
