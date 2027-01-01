"""One list of findings for every module. Secret values are never returned."""
import hashlib
import json
import re
import urllib.request

from buglocaliser.analysis.checkup import checkup, lint
from buglocaliser.analysis.modules import slow_patterns
from buglocaliser.analysis.dna import read_text_files
from buglocaliser.parsing.functions import split_lines

SECRETS = {
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Password or key in code": r"(?i)(?:password|passwd|secret|api_?key|token)\w*[\"']?\s*[:=]\s*[\"'][^\"']{8,}[\"']",
}
LITERAL = re.compile(r"""(["'])(?:(?!\1).){6,}\1|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}""")
PINNED = re.compile(r"^\s*([A-Za-z][\w.-]*)(?:\[[^\]]*\])?\s*==\s*([\w.]+)", re.M)


def make(category, kind, path, line, message, code="", level="Possible"):
    key = hashlib.sha256(f"{kind}|{path}|{message}|{line}".encode()).hexdigest()[:16]
    return {"key": key, "category": category, "kind": kind, "path": path, "line": line,
            "message": message, "code": code, "level": level}


def all_findings(data: bytes) -> list[dict]:
    files = {str(p): text for p, text in read_text_files(data) if text is not None}
    python = {p: t for p, t in files.items() if p.endswith(".py")}
    found = [make("Quality", f["kind"], f["path"], f["line"], f["message"], f["code"]) for f in checkup(python)]
    for path, text in files.items():
        test = "test" in path.lower()
        for number, line in enumerate(split_lines(text), 1):
            for kind, pattern in SECRETS.items():
                if not test and re.search(pattern, line):
                    found.append(make("Secrets", kind, path, number, "Move it out of the code and replace the key."))
                    break
    for path, source in list(python.items())[:300]:
        if "test" not in path.lower():
            lines = split_lines(source)
            for row, message in lint(path, source, "S301,S307,S324,S501,S506,S602,S605,S608,S701"):
                found.append(make("Security", "Risky code", path, row, message, lines[row - 1].strip()))
    for path, source in list(python.items())[:300]:
        try:
            lines = split_lines(source)
            for row in slow_patterns(source):
                found.append(make("Performance", "Call inside a loop", path, row,
                                  "May run once per item. Seen in the code, not measured.", lines[row - 1].strip()))
        except (SyntaxError, ValueError, RecursionError):
            continue
    for f in found:
        f["code"] = LITERAL.sub('"••••"', f["code"])  # hide any string that might be a secret
    return found


def ask_osv(queries: list) -> list:
    request = urllib.request.Request("https://api.osv.dev/v1/querybatch", json.dumps({"queries": queries}).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["results"]


def library_findings(data: bytes) -> dict:
    """Send only package names and versions to the OSV advisory database."""
    pins = {(m[0].lower(), m[1]): str(path) for path, text in read_text_files(data)
            if text and path.name == "requirements.txt" for m in PINNED.findall(text)}
    names = list(pins)[:500]
    queries = [{"package": {"name": n, "ecosystem": "PyPI"}, "version": v} for n, v in names]
    results = ask_osv(queries) if queries else []
    found = [make("Libraries", "Known advisory", pins[pin], 1, f"{pin[0]} {pin[1]}: {v['id']}",
                  f"https://osv.dev/vulnerability/{v['id']}", "Advisory")
             for pin, result in zip(names, results) for v in result.get("vulns", [])]
    return {"checked": len(names), "findings": found}
