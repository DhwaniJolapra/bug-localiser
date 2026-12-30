import ast


def extract_functions(source: str) -> list[dict]:
    """Return the name and line range of every function in some code."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append(
                {"name": node.name, "start": node.lineno, "end": node.end_lineno}
            )
    return found