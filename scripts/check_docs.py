"""Check Markdown, Python comments, and docstrings."""

import argparse
import ast
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tokenize
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
LINK_LABEL = re.compile(r"!?\[([^\]]+)\]\([^)]+\)")
FORBIDDEN_PUNCTUATION = {chr(0x2013), chr(0x2014)}
COMMAND = re.compile(
    r"^(Add|Build|Change|Check|Create|Examine|Install|Print|Read|Replace|Run|Verify|Write)\b"
)


def check_file(path: Path) -> list[str]:
    errors = []
    fence = None
    fenced_lines = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        where = f"{path.relative_to(ROOT)}:{line_number}"
        if FORBIDDEN_PUNCTUATION.intersection(line):
            errors.append(f"{where} use plain punctuation instead of an en dash or em dash")
        if line != line.rstrip():
            errors.append(f"{where} trailing whitespace")
        if line.startswith("```"):
            if fence is None:
                fence = line[3:].strip()
                fenced_lines = []
            else:
                if fence == "json":
                    try:
                        json.loads("\n".join(fenced_lines))
                    except json.JSONDecodeError as error:
                        errors.append(f"{where} invalid JSON example ({error.msg})")
                fence = None
            continue
        if fence is not None:
            fenced_lines.append(line)
            continue
        for match in LINK.finditer(line):
            target = urlsplit(match[1].strip("<>"))
            if not target.scheme and not target.netloc and target.path:
                destination = path.parent / unquote(target.path)
                if not destination.exists():
                    errors.append(f"{where} missing link target {match[1]!r}")
    if fence is not None:
        errors.append(f"{path.relative_to(ROOT)} has an unclosed code fence")
    return errors


def markdown_prose(path: Path):
    fenced = False
    block = []
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("- "):
            if block:
                yield " ".join(block)
                block.clear()
            yield line[2:]
            continue
        if not line.strip() or line.startswith(("#", "|", ">")):
            if block:
                yield " ".join(block)
                block.clear()
            if line.startswith("|") and not re.fullmatch(r"[| :\-]+", line):
                yield from line.strip("|").split("|")
            continue
        block.append(line)


def python_prose(path: Path):
    source = path.read_text(encoding="utf-8")
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            yield token.string[1:].strip()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            docstring = ast.get_docstring(node)
            if docstring:
                yield from re.split(r"\n\s*\n", docstring)


def check_prose(path: Path, blocks, checker: Path | None) -> list[str]:
    errors = []
    for block in blocks:
        prose = LINK_LABEL.sub(r"\1", block)
        prose = re.sub(r"`[^`]+`", " ITEM ", prose).strip()
        if not prose:
            continue
        if FORBIDDEN_PUNCTUATION.intersection(prose) or ";" in prose:
            errors.append(f"{path.relative_to(ROOT)}: check punctuation in {prose!r}")
        if checker:
            mode = "procedure" if COMMAND.match(prose) else "description"
            result = subprocess.run(
                [sys.executable, str(checker), mode],
                input=prose,
                text=True,
                capture_output=True,
            )
            if result.returncode:
                finding = (result.stdout or result.stderr).strip()
                errors.append(f"{path.relative_to(ROOT)}: {finding}\n  {prose}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ste-checker", type=Path, help="Path to the STE checker script")
    args = parser.parse_args()
    docs = sorted([*ROOT.glob("*.md"), *ROOT.glob("docs/**/*.md"), *ROOT.glob("examples/**/*.md")])
    sources = sorted(
        path
        for directory in ("src", "scripts", "examples", "tests")
        for path in (ROOT / directory).rglob("*.py")
    )
    errors = [error for path in docs for error in check_file(path)]
    for path in docs:
        errors.extend(check_prose(path, markdown_prose(path), args.ste_checker))
    for path in sources:
        errors.extend(check_prose(path, python_prose(path), args.ste_checker))
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(docs)} Markdown files and {len(sources)} Python files")


if __name__ == "__main__":
    main()
