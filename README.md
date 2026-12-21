# Postfiatd invariant and transaction-consequence evidence pack

Invariant checker set and dispatch, fee and native-asset creation
checks, fee gates, reserve gates, and applied / fee-only / retry /
fail consequences across the tel, tem, tef, ter, tes, and tec result
families at a pinned commit.
Evidence: `evidence/2026-12-22-invariant-consequences/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript). CI:
harness, upstream pin, manifest, tamper detection, clean clone;
separate tamper-abort expected-failure workflow.
