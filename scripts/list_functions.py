import ast
from pathlib import Path

path = Path("data/repos/DataDog__integrations-core/elastic/datadog_checks/elastic/elastic.py")
tree = ast.parse(path.read_text())

for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        print(node.name, "| lines", node.lineno, "to", node.end_lineno)
        