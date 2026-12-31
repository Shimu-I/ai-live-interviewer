"""Writes the front end's TypeScript types from the API (frontend/src/api/types.ts).

    python scripts/make_types.py            write the file
    python scripts/make_types.py --check    fail if it is out of date (used in CI)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "frontend" / "src" / "api" / "types.ts"


def ts(schema: dict) -> str:
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[1]
    if "anyOf" in schema:
        return " | ".join(dict.fromkeys(ts(s) for s in schema["anyOf"]))
    if "enum" in schema:
        return " | ".join(f'"{v}"' for v in schema["enum"])
    if "const" in schema:
        return f'"{schema["const"]}"'
    kind = schema.get("type")
    if kind == "array":
        inner = ts(schema["items"])
        return f"({inner})[]" if " | " in inner else f"{inner}[]"
    return {"integer": "number", "number": "number", "string": "string", "boolean": "boolean", "null": "null"}.get(kind, "unknown")


def render() -> str:
    from fastapi import FastAPI

    from app.api.router import router

    app = FastAPI()
    app.include_router(router)
    out = ["// Made by scripts/make_types.py from app/api/schemas.py. Do not edit by hand.\n"]
    for name, schema in sorted(app.openapi()["components"]["schemas"].items()):
        if name in ("HTTPValidationError", "ValidationError"):
            continue
        required = set(schema.get("required", []))
        is_input = name.endswith("In") or name in ("Login", "Signup")
        fields = [
            f"  {field}{'' if field in required or not is_input else '?'}: {ts(spec)};"
            for field, spec in schema.get("properties", {}).items()
        ]
        out.append(f"export interface {name} {{\n" + "\n".join(fields) + "\n}\n")
    return "\n".join(out)


if __name__ == "__main__":
    text = render()
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_text() != text:
            sys.exit("frontend/src/api/types.ts is out of date. Run: python scripts/make_types.py")
        print("types are up to date")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text)
        print(f"wrote {OUT.relative_to(ROOT)}")
