from __future__ import annotations

import json
import sys
import traceback


SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "print": print,
    "range": range,
    "round": round,
    "set": set,
    "str": str,
    "sum": sum,
    "tuple": tuple,
}


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read())
        code = payload["code"]
        inputs = payload.get("inputs", {})
        output_names = set(payload.get("outputs", []))

        globals_dict = {"__builtins__": SAFE_BUILTINS}
        locals_dict: dict = {}
        exec(code, globals_dict, locals_dict)
        execute = locals_dict.get("execute") or globals_dict.get("execute")
        if not callable(execute):
            raise ValueError("User code must define execute(inputs: dict) -> dict")

        raw_outputs = execute(inputs)
        if not isinstance(raw_outputs, dict):
            raise ValueError("execute() must return a dict")

        forwarded = {
            key: value
            for key, value in raw_outputs.items()
            if key in output_names and value is not None
        }
        print(json.dumps({"ok": True, "outputs": forwarded}, default=str))
        return 0
    except Exception as exc:  # noqa: BLE001 - all user-code failures become report errors.
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(exc),
                    "traceback": traceback.format_exc(limit=6),
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
