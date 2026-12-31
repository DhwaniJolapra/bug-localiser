import ast
import re


def extract_functions(source: str) -> list[dict]:
    """Return every function with its line range.

    "start" is the line of `def`. "top" also covers the decorators above it,
    such as @app.get("/users").
    """
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            top = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            found.append(
                {"name": node.name, "start": node.lineno, "top": top, "end": node.end_lineno}
            )
    return found


def split_lines(source: str) -> list[str]:
    """Split the way Python counts lines, so line numbers stay correct."""
    return re.split(r"\r\n|\r|\n", source)
