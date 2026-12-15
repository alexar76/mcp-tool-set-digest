# Comparing an MCP Hangar pin with a tool-set digest

An operator has a Hangar pin for `lookup` and a recording of a server's complete
`tools/list`. Can the recording reproduce that pin? Start with the original tool
definition for the same endpoint, protocol revision and authorization context.
A digest alone cannot recover discarded fields.

This diagnostic models the **whole-tool** rule in
[compute_tool_digest at 6191ca9](https://github.com/mcp-hangar/mcp-hangar/blob/6191ca9f7cb7a9e54b5e2b3aefe9eda2553242e1/src/mcp_hangar/domain/services/digest_computation.py)
and compares its inputs with [section 9](../SPEC.md#9-per-tool-digests-optional).
[ADR-033](https://github.com/mcp-hangar/docs/blob/03b2f387e946063895f1e49b08a631ca71eb0e6a/adr/ADR-033-a-pin-tells-a-structural-change-from-a-description-change.md#L302)
also describes a separate three-digest design. Its structural part distinguishes
an absent output schema from an empty one. The legacy comparison here applies
only to the whole-tool rule. It uses the local RFC 8785 encoder and never imports Hangar.

## Try it

Run from the root of this project with Python 3.9 or later.

```sh
echo '[{"name":"lookup","description":"Find","inputSchema":{"type":"object"},"outputSchema":{}}]' |
  python3 scripts/compare_hangar.py
python3 scripts/compare_hangar.py --check
```

Look at `perTool[0].differentMembers`. It contains `outputSchema`. The two
canonical objects sent to SHA-256 are, in order, Hangar legacy and TSD/1.

```json
{"description":"Find","inputSchema":{"type":"object"},"name":"lookup"}
```

```json
{"description":"Find","inputSchema":{"type":"object"},"name":"lookup","outputSchema":{}}
```

Removing that member leaves the legacy pin unchanged and changes the TSD/1
contract. A holder of the legacy pin alone cannot tell which definition was approved.
Keep the original pin and obtain a fresh observation before recording another profile.

| Input condition | Hangar whole-tool | TSD/1 per-tool contract |
|---|---|---|
| Description absent or empty | Omit | Include `""` |
| Input schema absent or empty object | Omit | Include `{}` |
| Output schema absent or null | Omit | Omit |
| Output schema empty object | Omit | Include `{}` |
| Description and both schemas populated with expected types | Include all | Same canonical object |
| Only a hint changes | Unchanged | Unchanged, separate extras digest changes |

## Comparing the right scope

* Compare the observed `hangarLegacyHex` with a saved legacy pin for the same
  declaration. `sameContractBytes` describes the two projections of **one input**.
  It cannot establish that two observations matched or that a call was authorized.
* `tsdSet.contract` covers the sorted array, including brackets even for one tool.
  Adding a second tool changes the set digest and leaves the first per-tool digest
  alone. Reordering the two leaves the set digest unchanged. Output rows retain
  their input indices. A name alone can be ambiguous when names repeat.
* Record `tsdExtrasHex` separately when annotations matter. Missing extras yield
  null. A refused input yields an error and no comparison. Collect all pages
  before comparing. The script refuses a response with `nextCursor`; a bare
  array makes completeness the caller's responsibility.
* The [fixtures](../vectors/hangar.json) include intentionally sparse inputs to
  isolate hashing rules. Validate MCP schema requirements separately. The
  diagnostic uses TSD/1's JSON parsing and limits and cannot predict how a
  different parser handled duplicate keys or out-of-range numbers.

These examples do not change the bytes or approval rules of `mcp-tool-set-digest/1`.
