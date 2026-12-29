# Why did TOMO say “completed”?

**Beginner.** TOMO checked what was reported. It did not run your tests. Think of someone inspecting a receipt. They can check what it says without witnessing the purchase.

Source snapshot [20c1b0fd](https://github.com/medevilunknown/TOMO/commit/20c1b0fdba866d2248e541c054ceec6f706a8d6eb74dc7462e131ea2e5b84ec2). These are static code observations. The example input is invented.

| ID | Source | Annotation |
|---|---|---|
| A | [cli.py lines 263–271](https://github.com/medevilunknown/TOMO/blob/20c1b0fdba866d2248e541c054ceec6f706a8d6eb74dc7462e131ea2e5b84ec2/src/tomo/cli.py#L263-L271) | The check command reads two JSON files and passes the planned checks and supplied evidence to the checker. |
| B | [harness.py lines 358–370](https://github.com/medevilunknown/TOMO/blob/20c1b0fdba866d2248e541c054ceec6f706a8d6eb74dc7462e131ea2e5b84ec2/src/tomo/harness.py#L358-L370) | For each planned ID, a reported pass needs at least eight characters of trimmed evidence. This tests length, not truth. |
| C | [harness.py lines 371–375](https://github.com/medevilunknown/TOMO/blob/20c1b0fdba866d2248e541c054ceec6f706a8d6eb74dc7462e131ea2e5b84ec2/src/tomo/harness.py#L371-L375) | Failure wins. Otherwise every planned row must pass and the list must be nonempty to complete. Extra IDs are reported separately. |

```mermaid
flowchart TD
  A["A · CLI"] -->|passes checks and reports| B["B · check each ID"]
  B -->|any failed · C| F["failed"]
  B -->|all passed and nonempty · C| P["completed"]
  B -->|otherwise · C| V["validating"]
```

Reading order — the command sends the planned IDs and reports to the checker. A failed check takes priority. Missing or inadequate reports leave unfinished work.

**Developer annotation.** In B, `elif e["passed"] and len(proof) < 8:` leaves a short success report open. For one check, changing only the evidence from `ok` to `12 tests passed` changes validating to completed. This is an input comparison, not a historical code change.

**Founder.** A completed plan cannot establish launch readiness without trustworthy run evidence. **Debugger.** Compare the requested ID and trimmed report first. **Maintainer.** Test seven and eight characters plus an empty plan before changing the rule. **Architect.** The CLI owns file parsing and the checker owns state aggregation. Intent behind the threshold is unknown.

**Teacher.** What if a report names a different check?

<details><summary>Reveal</summary>

If the only planned ID is absent, it stays open. The extra ID appears in unknown. The plan remains validating.

</details>

## API change exercise

Synthetic extracts from two versions of POST /notes. Both versions receive a parsed body. No middleware or storage implementation is supplied.

```python
# v1 notes.py, create, lines 1–2
def create(body):
    return store(body["text"])
# v2 notes.py, create, lines 1–4
def create(body):
    if not body.get("text"):
        return {"error": "empty"}, 400
    return store(body["text"])
```

For a body with text set to the empty string, v1 line 2 forwards it to store. In v2 lines 2–3 return 400 before that call. A nonempty string reaches store in both versions. The guard rejects falsey values, including missing text. It still accepts spaces. Success status, authentication, persistence and the author's reason are unknown. Inspect the route registration, middleware, store and change record. Test missing, empty, spaces and a normal note with a recording stub.
