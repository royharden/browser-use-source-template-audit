"""Source-only contract and synthetic policy; never imports browser-use."""
import ast
import hashlib
import json
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parent.parent / "pinned-source" / "browser-use-views.py.txt"
ALLOWED = "https://example.invalid/fixture"
SOURCE_SHA256 = "a2ee83b568bd3f055f11f5b4d021477dcbe918c80c2975de4f21063d0c45acb9"
INVALID = b'{"decision":"deny","reason":"invalid-action"}'
DENIED = b'{"decision":"deny","reason":"not-fixture-navigation"}'
WRITE = b'{"decision":"deny","reason":"action-not-allowed"}'
ALLOW = b'{"decision":"allow","reason":"fixture-navigation"}'


class SourceMismatch(ValueError):
    def __init__(self):
        super().__init__("SOURCE_MISMATCH")


def check_source(source: bytes) -> None:
    """Inspect declarations as AST data only, without resolving imports or names."""
    try:
        tree = ast.parse(source)
        classes = [n for n in ast.walk(tree)
                   if isinstance(n, ast.ClassDef) and n.name == "NavigateAction"]
        expected = ast.parse("class NavigateAction(BaseModel):\n"
                             "    url: str\n"
                             "    new_tab: bool = Field(default=False)\n").body[0]
        if len(classes) != 1 or classes[0] not in tree.body:
            raise SourceMismatch()
        if ast.dump(classes[0]) != ast.dump(expected):
            raise SourceMismatch()
        aliases = [n for n in ast.walk(tree)
                   if isinstance(n, ast.Name) and n.id == "GoToUrlAction"
                   and isinstance(n.ctx, ast.Store)]
        literal = ast.parse("GoToUrlAction = NavigateAction").body[0]
        matches = [n for n in tree.body if ast.dump(n) == ast.dump(literal)]
        if len(aliases) != 1 or len(matches) != 1:
            raise SourceMismatch()
    except (SyntaxError, ValueError, TypeError, RecursionError):
        raise SourceMismatch() from None


def navigation_keys(p: dict) -> bool:
    return "url" in p and not (set(p) - {"url", "new_tab"})


def navigation_boolean(p: dict) -> bool:
    return "new_tab" not in p or type(p["new_tab"]) is bool


def evaluate(raw: object) -> bytes:
    """Pure raw-input classification with shape/type precedence and no coercion."""
    if type(raw) is not dict or set(raw) != {"action", "parameters"}:
        return INVALID
    action, p = raw["action"], raw["parameters"]
    if type(action) is not str or type(p) is not dict:
        return INVALID
    if action == "navigate":
        if not navigation_keys(p):
            return INVALID
        if type(p["url"]) is not str:
            return INVALID
        if not navigation_boolean(p):
            return INVALID
        return ALLOW if p["url"] == ALLOWED and p.get("new_tab", False) is False else DENIED
    if action == "click":
        return WRITE if set(p) == {"index"} and type(p["index"]) is int else INVALID
    if action == "input_text":
        valid = (set(p) == {"index", "text"} and type(p["index"]) is int
                 and type(p["text"]) is str)
        return WRITE if valid else INVALID
    return INVALID


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("invalid JSON")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("invalid JSON")


def evaluate_records(records: list[bytes]) -> list[bytes]:
    """Bounded project-authored JSON records, preserving input order."""
    if (type(records) is not list or len(records) > 100
            or any(type(r) is not bytes or len(r) > 1024 for r in records)):
        raise ValueError("FIXTURE_LIMIT")
    results = []
    for record in records:
        try:
            raw = json.loads(record.decode("utf-8"), object_pairs_hook=unique_object,
                             parse_constant=reject_constant)
            results.append(evaluate(raw))
        except (ValueError, RecursionError):
            results.append(INVALID)
    return results


# All fixtures are authored here; CLI accepts no paths, URLs, or input records.
FIXTURES = [b'{"action":"navigate","parameters":{"url":"https://example.invalid/fixture"}}',
            b'{"action":"click","parameters":{"index":1}}',
            b'{"action":"input_text","parameters":{"index":1,"text":"synthetic"}}',
            b'{"action":"unknown","parameters":{}}']


def main() -> int:
    if len(sys.argv) != 1:
        print("FIXED_FIXTURES_ONLY", file=sys.stderr)
        return 2
    try:
        before = SOURCE.read_bytes()
        if hashlib.sha256(before).hexdigest() != SOURCE_SHA256:
            raise SourceMismatch()
        check_source(before)
        results = evaluate_records(FIXTURES)
        if SOURCE.read_bytes() != before:
            raise SourceMismatch()
    except (OSError, SourceMismatch):
        print("SOURCE_MISMATCH", file=sys.stderr)
        return 2
    for result in results:
        print(result.decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
