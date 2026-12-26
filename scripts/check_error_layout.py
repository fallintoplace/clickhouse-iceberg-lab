"""Keep custom package errors in errors.py."""

import ast
import sys
from pathlib import Path


def error_class(node: ast.ClassDef) -> bool:
    if node.name.startswith("_"):
        return False
    if node.name.endswith(("Error", "Exception")):
        return True
    return any(
        ast.unparse(base).split(".")[-1].endswith(("Error", "Exception"))
        for base in node.bases
    )


def main() -> int:
    root = Path(__file__).resolve().parents[1] / "src"
    problems = []
    for file in sorted(root.rglob("*.py")):
        if file.name == "errors.py":
            continue
        tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and error_class(node):
                problems.append(f"{file.relative_to(root)}:{node.lineno} {node.name} belongs in errors.py")
    for problem in problems:
        print(problem, file=sys.stderr)
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
