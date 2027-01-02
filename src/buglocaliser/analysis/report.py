"""Release checklist, chart numbers, project report and API reference."""
import ast
import warnings
from collections import Counter

ROUTES = {"get", "post", "put", "patch", "delete"}


def checklist(dna: dict, findings: list[dict]) -> list[dict]:
    """Each item states what was checked. Passing all of them is not proof of quality."""
    found = Counter(f["category"] for f in findings)

    def item(name, ok, detail):
        return {"name": name, "ok": ok, "detail": detail}

    return [
        item("No secrets found in code", not found["Secrets"] and not dna["env_file"], f"{found['Secrets']} open"),
        item("No risky code flagged", not found["Security"], f"{found['Security']} open"),
        item("Test files present", dna["test_files"] > 0, f"{dna['test_files']} found. They were not run"),
        item("README present", dna["readme"], "found" if dna["readme"] else "missing"),
        item("Dependencies listed", bool(dna["dependencies"]), f"{len(dna['dependencies'])} listed"),
    ]


def report(name: str, outcome: dict, plan: list[dict], checks: list[dict], skipped: list[str]) -> str:
    """Code snippets are left out, so the report never carries secrets."""
    lines = [f"# {name}: project report", "", f"**{outcome['title']}.** {outcome['detail']}", "", "## Fix in this order"]
    lines += [f"{n}. {f['kind']} at `{f['path']}:{f['line']}`. {f['how']}" for n, f in enumerate(plan, 1)] or ["Nothing flagged."]
    lines += ["", "## Checklist", *[f"- [{'x' if c['ok'] else ' '}] {c['name']} ({c['detail']})" for c in checks]]
    lines += ["", "## Not checked", *[f"- {s}" for s in skipped]]
    return "\n".join(lines) + "\n"


def api_reference(files: dict[str, str]) -> str:
    out = ["# API reference", ""]
    for path, source in sorted(files.items()):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for d in node.decorator_list:
                if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in ROUTES
                        and d.args and isinstance(d.args[0], ast.Constant) and str(d.args[0].value).startswith("/")):
                    inputs = ", ".join(a.arg for a in [*node.args.args, *node.args.kwonlyargs] if a.arg != "self")
                    out += [f"## {d.func.attr.upper()} {d.args[0].value}", "",
                            ast.get_docstring(node) or "No description in the code.", "",
                            f"- Function: `{node.name}` in `{path}:{node.lineno}`",
                            f"- Inputs: {inputs or 'none'}", ""]
    return "\n".join(out) + ("\n" if len(out) > 2 else "No endpoints detected.\n")
