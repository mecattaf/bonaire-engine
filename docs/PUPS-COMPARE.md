# Comparing the three 443-position CPU trials

**Look first at verified expert fills, then at observed root traffic and time.** On this prompt the layer and grouped previews both require 7,689 fills. If grouping improves elapsed time, the savings cannot come from a smaller logical expert payload between those two runs. Check repeated projection work, cache warmth, system traffic and available memory before assigning a cause.

This [offline checker](../qualification/pups_check/compare.py) is only for three already reviewed receipts from the same boot. It imports the existing [individual checks](../qualification/pups_check/layer.py) for each trial, then joins their evidence. Printed summaries alone omit boot identity, hardware counters' identity and absolute stamps. Keep the original receipt directories intact and finish all writes before comparison. No executable from a preview is launched.

## Inputs

Use the [individual receipt instructions](../qualification/pups_check/README.md#the-separate-seven-chunk-comparison) and [grouped checks](../qualification/pups_check/README.md#optional-grouped-comparison) first. Each option takes a saved receipt directory, the directory containing its own extracted executable and manifest, and the planned number of observer intervals for that run. Use the same extracted layer preview that supplied the control's `443.u32`. The control's executable comes from the original December 21 preview.

```sh
python3 -B qualification/pups_check/compare.py \
  --control "${CONTROL_RESULT:?}" "${CONTROL_TRIALS:?}" "${CONTROL_INTERVALS:?}" \
  --layer   "${LAYER_RESULT:?}"   "${LAYER_TRIALS:?}"   "${LAYER_INTERVALS:?}" \
  --group   "${GROUP_RESULT:?}"   "${GROUP_TRIALS:?}"   "${GROUP_INTERVALS:?}"
```

The command prints one JSON comparison on success. A failed stage or observer preserves its recorded nonzero status when encountered. Missing or inconsistent evidence produces no partial comparison. Keep refusals and partial logs for separate review. An incomplete set is not a reason to run the missing trials.

The checker requires identical boot IDs, observed interface, interrupt line, online CPU set, negotiated NFS read size and input digest. It verifies distinct expected binary hashes and the matching stage labels. Mount IDs can differ across observer namespaces. Each individual observer must retain its own mount identity. The comparison allows different interval counts, chronological orders and measured slot counts. These may all affect interpretation.

The absolute trial stamps must be separate. Neither trial may fall inside another trial's enclosing counter window, including the time taken to collect the starting sample. Idle margins of two windows may overlap. The result preserves the chronological order and a digest of the boot ID. Review the [original observer records](PUPS-PROBE.md) alongside each trial, especially gaps, start temperatures, cache history and unrelated traffic.

## Read the comparison

| Field | Denominator and scope |
|---|---|
| `schedule_requests`, `schedule_hits` | Validated schedule-specific counters. Control and layer look up 25,913 chunk requests. Group first combines identical requests and performs 7,689 lookups. Comparing their hit percentages would penalize the work it eliminated. |
| `expert_fills`, `expert_bytes` | One complete fill is 850,688 logical bytes. Control uses the [slot-dependent replay](../qualification/evidence/2026-12-21/loyal/layer/control443.json). Layer and group each read 6,540,940,032 logical bytes. Dense startup files and Engram are separate. |
| `expert_bytes_per_input`, `step_ms_per_input` | Divide the expert bytes and first model step by 443 input positions. The step includes the first output head. Each trial predicts once. This cannot measure sustained generation speed. |
| `load_ms`, `step_ms`, `system_window.trial_ns` | Reported model load, reported step and the complete stamped command respectively. The stamped interval also includes surrounding work. |
| `window_server_bytes_per_read` | Root NFS server read bytes divided by root READ operations. A zero denominator produces JSON `null`. These counters include other clients of the same mounted root on the observed system. |
| `window_server_bytes_per_second` | Root server read bytes divided by the observer's enclosing `elapsed_ns` in seconds. The absolute baseline contributes no bytes. The leading and trailing margins remain visible. Interface RX includes other traffic and protocol overhead. |
| `differences` | Signed changes. For example, `group_minus_layer` subtracts layer from group. A negative step time means the grouped observation took less time. System-window deltas compare raw totals over the displayed window lengths. |

A machine with a warm file cache can report identical logical fills and far fewer NFS reads. The observer sees whole-root activity, so subtracting model bytes from RX or dividing NFS bytes by logical fills cannot isolate a cache-hit rate. Neither counter establishes physical disk activity.

**Evidence boundary.** The checker verifies the supplied archives' extracted files against pinned manifests. The corresponding hashes report expected executables and model manifest. They cannot authenticate the actual process, invocation, mounted model files or console identity. Retain the independent launch, integrity, lease, thermal and kernel records. A successful comparison confers no admission, hardware qualification, causal speedup or agent capability.

The [tests](../tests/test_loyal_receipt_compare.py) use synthetic captures. All five passed on Strix with stand-in preview lookups and again with all three real extracted manifests and files. The latter uses `PUPS_COMPARE_PREVIEWS` pointing to the parent of the three original extraction directories. Neither test runs a preview.
