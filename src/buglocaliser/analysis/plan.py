"""What to fix first, why it matters and how. Rules, not a measured risk score."""
from buglocaliser.analysis.codemap import build_map
from buglocaliser.parsing.functions import extract_functions

# Finding type: (priority, why it matters, how to fix it)
ADVICE = {
    "Secrets": (1, "Anyone who can see the code can use it.",
                "Read it from an environment variable, then replace the old value with a new one."),
    "Security": (2, "This pattern can let unexpected input do harm.",
                 "Never build commands or queries by joining user input. Use the library's safe options."),
    "Libraries": (3, "A published advisory affects this version.",
                  "Read the advisory, upgrade to a fixed version and run your tests."),
    "Possible mistake": (4, "This may behave differently from what you intended.",
                         "Read the message, confirm it is real, then add a test for that case."),
    "Call inside a loop": (5, "It may repeat a slow call once per item.",
                           "Fetch everything in one call before the loop, if the data allows."),
    "Endpoint without error handling": (6, "An unexpected failure may reach users as a server error.",
                                        "Handle the errors you expect, or add one central error handler."),
    "Hard to change safely": (7, "Long, branching functions are easy to break.",
                              "Split it into smaller functions, testing as you go."),
}


def prioritise(findings: list[dict], files: dict[str, str]) -> list[dict]:
    """Most urgent type first; within a type, the most used function first."""
    codemap = build_map(files)
    callers = {}
    for _, target in codemap["edges"]:
        f = codemap["functions"][target]
        callers[f["path"], f["line"]] = callers.get((f["path"], f["line"]), 0) + 1
    spans = {p: extract_functions(s) for p, s in files.items() if p not in codemap["skipped"]}
    out = []
    for item in findings:
        priority, why, how = ADVICE.get(item["kind"]) or ADVICE[item["category"]]
        inside = [f for f in spans.get(item["path"], []) if f["top"] <= item["line"] <= f["end"]]
        function = min(inside, key=lambda f: f["end"] - f["top"]) if inside else None
        used = callers.get((item["path"], function["start"]), 0) if function else 0
        out.append({**item, "priority": priority, "why": why, "how": how, "used_by": used,
                    "function": function["name"] if function else ""})
    return sorted(out, key=lambda f: (f["priority"], -f["used_by"], f["path"], f["line"]))


def verdict(plan: list[dict]) -> dict:
    urgent = sum(f["priority"] <= 3 for f in plan)
    if urgent:
        return {"level": "stop", "title": "Fix before release",
                "detail": f"{urgent} security-related item(s), and {len(plan) - urgent} other(s)."}
    if plan:
        return {"level": "check", "title": "Review before release",
                "detail": f"{len(plan)} item(s) to look at. No security problems were flagged."}
    return {"level": "clear", "title": "Nothing flagged",
            "detail": "These checks found nothing. That is not proof the project is ready."}
