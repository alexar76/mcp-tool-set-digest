"""Compare the Hangar legacy whole-tool projection with TSD/1 on the same JSON.

Diagnostic only. See notes/hangar.md for the pinned rule and scope. No network.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "implementations" / "python"))
import tool_set_digest as tsd  # noqa: E402

HANGAR_REVISION = "6191ca9f7cb7a9e54b5e2b3aefe9eda2553242e1"


def compare(text: str) -> dict:
    tools = tsd.tools_of(tsd.parse(text))
    contract, _ = tsd.contract(tools)
    extras, _ = tsd.extras(tools)
    rows = []
    for index, tool in enumerate(tools):
        # Keep the original value here. TSD's defaults lose the distinction
        # between a missing member and a member with the wrong type.
        legacy = {key: tool[key] for key in tsd.CONTRACT_MEMBERS
                  if key in tool and tool[key] not in (None, "", {}, [])}
        if tsd.deeper_than(legacy, 1):
            raise tsd.DigestError("TSD-DEPTH", "legacy projection exceeds comparison depth")
        legacy_text = tsd.canonical(legacy)
        entry = tsd.contract_entry(tool)
        entry_text = tsd.canonical(entry)
        per_tool = tsd.per_tool([tool])[0]
        rows.append({
            "index": index, "name": tool["name"],
            "hangarLegacyHex": hashlib.sha256(legacy_text.encode()).hexdigest(),
            "tsdContractHex": per_tool["contract"]["hex"],
            "tsdExtrasHex": per_tool["extras"]["hex"] if per_tool["extras"] else None,
            "differentMembers": [k for k in tsd.CONTRACT_MEMBERS if
                                 (k in legacy) != (k in entry) or
                                 (k in legacy and tsd.canonical(legacy[k]) != tsd.canonical(entry[k]))],
            "sameContractBytes": legacy_text == entry_text,
        })
    return {"hangarRevision": HANGAR_REVISION, "tsdProfile": "mcp-tool-set-digest/1",
            "tsdSet": {"contract": contract, "extras": extras}, "perTool": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the published comparisons")
    args = parser.parse_args()
    if args.check:
        cases = json.loads((ROOT / "vectors" / "hangar.json").read_text(encoding="utf-8"))
        for case in cases:
            try:
                result = compare(json.dumps(case["input"]))
            except tsd.DigestError as exc:
                result = {"error": exc.code}
            if result != case["expected"]:
                sys.exit("Hangar comparison differs for " + case["id"])
        print(f"Hangar legacy comparison: {len(cases)} cases passed")
        return 0
    try:
        result = compare(sys.stdin.read())
    except tsd.DigestError as exc:
        print(json.dumps({"error": exc.code}))
        return 1
    except (ValueError, RecursionError):
        print(json.dumps({"error": "invalid JSON input"}))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
