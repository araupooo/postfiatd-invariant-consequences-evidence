# Index — 2026-12-22 invariants and transaction consequences

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Every claim in REPORT.md maps to a pinned citation or a harness case
(`harness/model.py`, output in `logs/harness.json` / `logs/harness.log`).
TER.h = `include/xrpl/protocol/TER.h`;
InvariantCheck.h = `src/xrpld/app/tx/detail/InvariantCheck.h`;
InvariantCheck.cpp = `src/xrpld/app/tx/detail/InvariantCheck.cpp`;
ApplyContext.cpp = `src/xrpld/app/tx/detail/ApplyContext.cpp`;
Transactor.cpp = `src/xrpld/app/tx/detail/Transactor.cpp`;
apply.cpp = `src/xrpld/app/tx/detail/apply.cpp`;
applySteps.h = `src/xrpld/app/tx/applySteps.h`;
Fees.h = `include/xrpl/protocol/Fees.h`;
Protocol.h = `include/xrpl/protocol/Protocol.h`.

| Claim | Source / case | Label |
|---|---|---|
| six TER families, ranges, consequences (F1) | TER.h:40-284; ter_ranges | verified |
| declared counts 17/50/22/14/1/84 = 188 (F1) | TER.h:52-364; ter_counts_total | verified |
| classification half-open intervals, tec unbounded (F1) | TER.h:650-688; ter_class_boundaries | verified |
| spot codes tem/tef/ter/tel/tec (F1) | TER.h:57,92,105,114,183,216-225,302-314; ter_specific_codes | verified |
| NotTEC excludes tec, fee-safety rationale (F1) | TER.h:570-612; nottec_excludes_tec | verified; rationale documented-only |
| 24 invariant checkers, tuple order (F2) | InvariantCheck.h:930-953; invariant_tuple_count | verified |
| visitEntry/finalize interface (F2) | InvariantCheck.h:50-93 | documented-only |
| all finalizers run, no short-circuit (F2) | ApplyContext.cpp:96-137 | documented-only |
| first failure tec, second failure tef (F2) | ApplyContext.cpp:79-93; invariant_failure_* | verified |
| checker exception escalates as failure (F2) | ApplyContext.cpp:138-148; invariant_exception_escalates | verified |
| invariants only on tes/tec (F2) | ApplyContext.cpp:150-165; harness assertion | verified |
| assert(enforce) developer layer (F2) | InvariantCheck.cpp:46-68 | documented-only |
| fee check: negative / >= supply / > specified (F3) | InvariantCheck.cpp:136-173; fee_check_* | verified |
| INITIAL_XRP cap 100000000000000000 drops (F3) | STAmount.h:76; fee_check_just_below_initial | verified |
| XRPNotCreated net == -fee, not positive (F3) | InvariantCheck.cpp:231-262; xrp_created_*, xrp_destroyed_* | verified |
| paychan amount-minus-balance (F3) | InvariantCheck.cpp:175-229; xrp_paychan_amount_minus_balance | verified |
| deleted paychan/escrow after-side ignored (F3) | InvariantCheck.cpp:175-229; xrp_*_delete_after_ignored | verified |
| non-native escrow ignored (F3) | InvariantCheck.cpp:175-229; xrp_escrow_nonxrp_ignored | verified |
| 128-bit accumulator, no 64-bit wrap (F3) | InvariantCheck.h:129-131; xrp_net_wide_accumulator | verified |
| balance native and 0..INITIAL_XRP (F3) | InvariantCheck.cpp:264-312; balance_bounds | verified |
| NoBadOffers, AccountRootsNotDeleted (F3) | InvariantCheck.cpp:314-356,451-502 | documented-only |
| preflight malformed fee temBAD_FEE (F4) | Transactor.cpp:213-219; preflight_fee_negatives | verified |
| base fee per signer (F4) | Transactor.cpp:331-346; base_fee_signers | verified |
| owner-reserve fee = increment, assert >100x base (F4) | Transactor.cpp:348-367; owner_reserve_fee_is_increment | verified |
| checkFee branch order, tel/ter/tec split (F4) | Transactor.cpp:380-443; check_fee_* | verified |
| payFee deducts before body, tefINTERNAL (F4) | Transactor.cpp:445-480 | documented-only |
| reserve = base + ownerCount * increment (F5) | Fees.h:31-56; reserve_arithmetic | verified |
| reserve gate equality passes, below tec (F5) | CreateTicket.cpp:86-90; reserve_gate_* | verified |
| per-type reserve tec codes (F5) | CreateCheck.cpp:169-172; Escrow.cpp:500-503; CreateOffer.cpp:823-831; SetTrust.cpp:406,687,717 | documented-only |
| metadata cap 5200, tecOVERSIZE above (F6) | Protocol.h:54; Transactor.cpp:1266-1269; consequence_oversize_boundary | verified |
| tec fail-hard discards, not applied (F6) | Transactor.cpp:1272-1278; consequence_tec_fail_hard_discards | verified |
| tec hard fail fee-only reset; retry not applied (F6) | applySteps.h:44-52; Transactor.cpp:1279-1374; consequence_tec_* | verified |
| special tec codes reset under retry (F6) | Transactor.cpp:1279-1374; consequence_special_tec_resets_even_retry | verified; cleanups documented-only |
| reset fee capped at balance, missing payer tef (F6) | Transactor.cpp:1145-1200; reset_fee_capped_at_balance | verified |
| invariant fail reset, second check, tef escalation (F6) | Transactor.cpp:1375-1405; consequence_invariant_* | verified |
| negative final fee throws; fee destroyed closed (F6) | Transactor.cpp:1407-1424 | documented-only |
| applyTransaction Success/Fail/Retry mapping (F6) | apply.cpp:248-304; apply_transaction_mapping | verified |
| batch inner applied iff tes/tec (F6) | apply.cpp:185-240 | documented-only |
| constants digest | harness/model.py; constants_canonical_sha256_full | verified |
