# Postfiatd invariant and transaction-consequence evidence

Pinned commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
(postfiatorg/postfiatd). Every line citation below was verified with
`grep -n` / direct reads on a local checkout at that pin
(`git rev-parse HEAD` equal to the pin). Labels: **verified** =
citation plus harness case; **modelled** = arithmetic or taxonomy
reproduced in `harness/model.py`; **documented-only** = cited in
source, not modelled; **unproven** = not established by this pack.

Limits, stated plainly: no live node was run, no transaction was
applied, and no ledger was observed. Live invariant, fee, reserve,
and consequence behaviour is **unproven**. The harness is a synthetic
Python-stdlib model over the cited rules; it does not execute
postfiatd code, signature checking, amendment gating, or ledger
access. Those paths are **documented-only** where cited and otherwise
**unproven**. Any node's configured base fee, reserve base, and
reserve increment are **unproven**; the harness fee settings
(base 10, reserve 10,000,000, increment 2,000,000 drops) are
synthetic arithmetic inputs, not a claim about a live ledger.

File shorthands: TER.h = `include/xrpl/protocol/TER.h`;
InvariantCheck.h = `src/xrpld/app/tx/detail/InvariantCheck.h`;
InvariantCheck.cpp = `src/xrpld/app/tx/detail/InvariantCheck.cpp`;
ApplyContext.cpp = `src/xrpld/app/tx/detail/ApplyContext.cpp`;
Transactor.cpp = `src/xrpld/app/tx/detail/Transactor.cpp`;
apply.cpp = `src/xrpld/app/tx/detail/apply.cpp`;
applySteps.h = `src/xrpld/app/tx/applySteps.h`;
Fees.h = `include/xrpl/protocol/Fees.h`;
Protocol.h = `include/xrpl/protocol/Protocol.h`.

## 1. Result taxonomy: tel, tem, tef, ter, tes, tec (F1)

- Six result families occupy stable numeric ranges (TER.h:40-46,
  71-87, 146-166, 190-214, 235-245, 248-284): `tel` local error
  -399..-300 (non-consensus only, not forwarded, no fee check);
  `tem` malformed -299..-200 (not applied, not forwarded, cannot
  succeed in any imagined ledger); `tef` failure -199..-100 (not
  applied, not forwarded, could succeed in an imagined ledger);
  `ter` retry -99..-1 (not applied, may be forwarded only as
  `terQUEUED`, might succeed later); `tesSUCCESS` 0 (applied,
  forwarded); `tec` claim-fee-only 100..255 (applied, forwarded,
  fee claimed and sequence consumed even when the transaction has
  no other effect). Declared codes at the pin: 17 tel, 50 tem,
  22 tef, 14 ter, 1 tes, 84 tec, 188 total; the last declared tec
  code is `tecNO_DELEGATE_PERMISSION` 198 (TER.h:364), so 199..255
  are range headroom, not declared codes. **verified**
  (`ter_ranges`, `ter_counts_total`)
- Classification helpers are half-open interval tests
  (TER.h:650-688): `isTelLocal` [-399,-299), `isTemMalformed`
  [-299,-199), `isTefFailure` [-199,-99), `isTerRetry` [-99,0),
  `isTesSuccess` is code == 0, and `isTecClaim` is code >= 100 with
  no upper bound, so an out-of-range value such as 10000 still
  classifies as tec while 1..99 classify as none of the six.
  **verified** (`ter_class_boundaries`)
- Spot codes used below: `telINSUF_FEE_P` -394, `temBAD_FEE` -295,
  `temBAD_SIGNATURE` -281, `temDISABLED` -272,
  `tefINVARIANT_FAILED` -182, `terINSUF_FEE_B` -97,
  `terNO_ACCOUNT` -96, `terQUEUED` -89, `tecINSUFF_FEE` 136,
  `tecINSUFFICIENT_RESERVE` 141, `tecOVERSIZE` 145,
  `tecINVARIANT_FAILED` 147, `tecEXPIRED` 148 (TER.h:57, 92, 105,
  114, 183, 216-217, 226, 302, 307, 311, 313-314). **verified**
  (`ter_specific_codes`)
- Preflight returns `NotTEC`, a type that cannot be constructed
  from a tec code (TER.h:570-612). The stated reason is fee safety:
  preflight runs before signature checking, so a tec return there
  would let a malicious submitter charge a large fee to an account
  without its valid signature. **verified** for the type exclusion
  (`nottec_excludes_tec`); the signature-ordering rationale is
  **documented-only**.

## 2. The invariant checker set and dispatch (F2)

- Twenty-four checkers run for every applied transaction, in tuple
  order (InvariantCheck.h:930-953): TransactionFeeCheck,
  AccountRootsNotDeleted, AccountRootsDeletedClean,
  LedgerEntryTypesMatch, XRPBalanceChecks, XRPNotCreated,
  NoXRPTrustLines, NoDeepFreezeTrustLinesWithoutFreeze,
  TransfersNotFrozen, NoBadOffers, NoZeroEscrow,
  ValidNewAccountRoot, ValidNFTokenPage, NFTokenCountTracking,
  ValidClawback, ValidMPTIssuance, ValidPermissionedDomain,
  ValidPermissionedDEX, ValidAMM, NoModifiedUnmodifiableFields,
  ValidPseudoAccounts, ValidLoanBroker, ValidLoan, ValidVault.
  Each implements `visitEntry(isDelete, before, after)` per modified
  ledger entry plus `finalize(tx, result, fee, view, journal)`
  (prototype, InvariantCheck.h:50-93). **verified**
  (`invariant_tuple_count`); the per-checker rules beyond sections
  3-4 are **documented-only** in this pack.
- Dispatch visits every modified entry with every checker, then
  runs every finalizer: the code deliberately avoids a short-circuit
  fold so every failed invariant logs, not just the first
  (ApplyContext.cpp:96-137). Any false finalizer, or an exception
  thrown inside a checker, converts the result through
  `failInvariantCheck` (ApplyContext.cpp:79-93, 138-148): a first
  failure becomes `tecINVARIANT_FAILED` (fee may still be claimed);
  failing again from `tecINVARIANT_FAILED` or
  `tefINVARIANT_FAILED` becomes `tefINVARIANT_FAILED`, which does
  not get included in a ledger. **verified**
  (`invariant_failure_first_tec`, `invariant_failure_second_tef`,
  `invariant_exception_escalates`, `invariant_pass_keeps_result`)
- `checkInvariants` asserts its input is `tesSUCCESS` or a tec code
  (ApplyContext.cpp:150-165): invariants are only checked on a
  transaction that is being applied, never on a tem/tef/ter/tel
  rejection. **verified** (harness assertion mirrors it)
- Invariants are expected never to fail outside tests that
  deliberately break them; `assert(enforce)` sites are a
  developer-facing second layer that fires in unit tests or develop
  builds without the relevant amendment (InvariantCheck.cpp:46-68).
  **documented-only**

## 3. Fee and balance invariants (F3)

- TransactionFeeCheck (InvariantCheck.h:94-120;
  InvariantCheck.cpp:127-173) rejects three cases: a negative fee
  charged; a fee greater than or equal to the entire initial supply
  `INITIAL_XRP` (100,000,000,000,000,000 drops, the native-amount
  cap at `include/xrpl/protocol/STAmount.h:76`); and a fee charged
  above the fee the transaction itself specifies. Charging less
  than specified is allowed, and a zero fee passes when zero was
  specified. The boundary is exact: `INITIAL_XRP - 1` passes,
  `INITIAL_XRP` fails. **verified** (`fee_check_equal_and_less`,
  `fee_check_negatives`, `fee_check_just_below_initial`)
- XRPNotCreated (InvariantCheck.h:122-150;
  InvariantCheck.cpp:175-262) sums the net native-asset change over
  modified account roots (balance), payment channels
  (amount minus balance), and escrows (amount, only when
  native-denominated). The after side of a deleted payment channel
  or escrow is ignored because its amount fields are not adjusted
  on deletion. Finalize requires both: net change not positive
  (nothing created), and the negative net change exactly equal to
  the fee charged (only the fee destroyed). Destroying more than
  the fee fails just as creating does. The accumulator is a 128-bit
  integer so a total that would wrap 64 bits is still seen
  (InvariantCheck.h:129-131). **verified**
  (`xrp_not_created_fee_only`, `xrp_created_rejected`,
  `xrp_destroyed_beyond_fee_rejected`,
  `xrp_paychan_amount_minus_balance`,
  `xrp_paychan_delete_after_ignored`,
  `xrp_escrow_delete_after_ignored`, `xrp_escrow_nonxrp_ignored`,
  `xrp_net_wide_accumulator`)
- XRPBalanceChecks (InvariantCheck.h:216-238;
  InvariantCheck.cpp:264-312) checks both the before and after
  balance of every modified account root: the balance must be
  native-denominated and within 0..`INITIAL_XRP` inclusive. A
  pre-existing bad before-balance therefore fails the check even if
  the after-balance is repaired. **verified** (`balance_bounds`);
  the before-side reach is **documented-only** beyond the cited
  lines.
- NoBadOffers rejects a negative pays/gets amount or a
  native-to-native offer, again on before and after entries
  (InvariantCheck.cpp:314-356). AccountRootsNotDeleted allows a
  deleted account root only for a successful account-delete
  transaction (InvariantCheck.cpp:451-502). **documented-only**

## 4. Fee gates before apply: preflight and preclaim (F4)

- Preflight rejects a malformed fee field outright: non-native,
  negative, or not a legal amount returns `temBAD_FEE`
  (Transactor.cpp:213-219). A tem result is never applied and never
  claims a fee, so a malformed fee cannot be charged. **verified**
  (`preflight_fee_negatives`)
- The base fee is the ledger base fee plus one more base fee per
  multisigner (Transactor.cpp:331-346): 0 signers cost 1x, 1 signer
  2x, 5 signers 6x. The owner-reserve fee used by some transactions
  is exactly the reserve increment, with an assertion (not a runtime
  gate) that the increment exceeds 100x the base fee
  (Transactor.cpp:348-367). **verified** (`base_fee_signers`,
  `owner_reserve_fee_is_increment`); load scaling of the minimum
  fee (`minimumFee`, Transactor.cpp:369-377) is **documented-only**.
- `checkFee` branch order (Transactor.cpp:380-443), each branch a
  distinct consequence:
  1. Non-native fee field: `temBAD_FEE`.
  2. Batch inner transaction: fee must be exactly zero, else
     `temBAD_FEE`; zero passes immediately.
  3. Illegal or negative fee: `temBAD_FEE`.
  4. Open ledger only: fee below the load-scaled minimum returns
     `telINSUF_FEE_P` (local, not forwarded). On a closed ledger
     this sufficiency check is skipped entirely.
  5. Zero fee passes before any account read, so a zero-fee
     transaction from a missing account passes this gate.
  6. Missing payer account (delegate if present, else source):
     `terNO_ACCOUNT` (retry class, not applied).
  7. Balance below fee: on a closed ledger with a non-zero balance
     the result is `tecINSUFF_FEE` (applied, fee claimed, sequence
     consumed); on an open ledger, or with a zero balance, it is
     `terINSUF_FEE_B` (not applied, not forwarded). Balance exactly
     equal to the fee passes.
  **verified** (`check_fee_open_insufficient_tel`,
  `check_fee_closed_skips_due`, `check_fee_batch_zero_rule`,
  `check_fee_zero_before_account_read`, `check_fee_no_account_ter`,
  `check_fee_balance_below_fee_open_ter`,
  `check_fee_balance_below_fee_closed_tec`,
  `check_fee_zero_balance_closed_ter`,
  `check_fee_balance_equals_fee`)
- `payFee` deducts the specified fee from the payer (delegate or
  source) before the transaction body runs, so the fee is not
  available to spend inside the transaction; a missing payer entry
  at that point is `tefINTERNAL` (Transactor.cpp:445-480).
  **documented-only**

## 5. Reserve consequences (F5)

- The account reserve is `reserve + ownerCount * increment`
  (Fees.h:31-56), where the three fee settings are fixed for a
  ledger and change only between ledgers. With the synthetic
  settings, owner counts 0, 1, 3 reserve 10,000,000, 12,000,000,
  and 16,000,000 drops. **verified** (`reserve_arithmetic`)
- The recurring gate pattern for creating an owned object is: prior
  balance below `accountReserve(ownerCount + 1)` returns a tec
  reserve code, so the fee is claimed and the sequence consumed but
  the object is not created; equality passes. Examples at the pin:
  ticket creation `tecINSUFFICIENT_RESERVE`
  (`src/xrpld/app/tx/detail/CreateTicket.cpp:86-90`), check creation
  (`CreateCheck.cpp:169-172`), escrow creation
  (`Escrow.cpp:500-503`), offer creation `tecINSUF_RESERVE_OFFER`
  (`CreateOffer.cpp:823-831`), trust-line creation
  `tecINSUF_RESERVE_LINE` / `tecNO_LINE_INSUF_RESERVE`
  (`SetTrust.cpp:406,687,717`). The specific tec code varies by
  transaction type; the consequence class does not. **verified**
  for the gate arithmetic and equality boundary
  (`reserve_gate_equality_and_below`); per-transaction code choice
  is **documented-only**.
- Reserve is a balance floor, not a separate escrow: the same drops
  count toward the balance checked by XRPBalanceChecks and
  XRPNotCreated, so creating an object does not itself destroy or
  create native asset; only the fee does. **modelled** (follows
  from sections 3 and 5 citations together)

## 6. Apply consequences: applied, fee-only, retry, fail (F6)

- In `Transactor::operator()` (Transactor.cpp:1213-1430) a
  transaction starts applied only on `tesSUCCESS`. Metadata size
  above the 5,200-entry cap (`oversizeMetaDataCap`, Protocol.h:54)
  rewrites the result to `tecOVERSIZE` before consequence handling;
  exactly 5,200 does not. **verified**
  (`consequence_oversize_boundary`)
- A tec result under the fail-hard flag discards all changes and is
  not applied (Transactor.cpp:1272-1278). Otherwise a tec result is
  a hard fail when retry is not assured (`isTecClaimHardFail`,
  applySteps.h:44-52): the context is reset to a fee-only claim
  (changes discarded, fee charged, sequence or ticket consumed) and
  the transaction is applied with its tec code. With retry assured,
  an ordinary tec result is not applied at all, leaving it to be
  retried; four special tec codes (`tecOVERSIZE`, `tecKILLED`,
  `tecINCOMPLETE`, `tecEXPIRED`) reset and apply even under retry,
  additionally removing unfunded offers, obsolete trust lines, or
  expired offers/credentials found during processing
  (Transactor.cpp:1279-1374). **verified**
  (`consequence_tes_applied`, `consequence_tec_retry_not_applied`,
  `consequence_tec_hard_fee_only_reset`,
  `consequence_tec_fail_hard_discards`,
  `consequence_special_tec_resets_even_retry`); the cleanup removals
  are **documented-only**.
- Reset caps the charged fee at the payer balance and returns
  `tefINTERNAL` with zero fee if the account (or delegate payer) is
  missing (Transactor.cpp:1145-1200). Charging less than specified
  here is exactly the case TransactionFeeCheck permits.
  **verified** (`reset_fee_capped_at_balance`)
- Invariants run only when applied (Transactor.cpp:1375-1405). On
  `tecINVARIANT_FAILED` the context resets to a fee-only claim and
  invariants run a second time on that reduced change set; if the
  fee claim itself fails invariants the result escalates to
  `tefINVARIANT_FAILED` and the transaction is not applied. A
  negative final fee throws rather than applying
  (Transactor.cpp:1407-1413), and on a closed ledger the charged fee
  is destroyed in the ledger header accounting
  (Transactor.cpp:1415-1424). **verified**
  (`consequence_invariant_fail_then_fee_claim`,
  `consequence_invariant_double_fail_tef_not_applied`); the throw
  and header accounting are **documented-only**.
- `applyTransaction` maps the outcome for consensus
  (apply.cpp:248-304): applied is Success; not applied with a tef,
  tem, or tel result is Fail (no retry); anything else not applied
  (the ter family) is Retry; an escaping exception is Fail. Batch
  inner transactions are applied exactly when their result is
  tes or tec (apply.cpp:185-240). **verified**
  (`apply_transaction_mapping`); batch mode handling is
  **documented-only**.

## 7. Negative cases, collected

- Fee: negative, above specified, at/above initial supply, malformed
  field, batch non-zero, below open-ledger minimum, payer missing,
  balance below fee in each ledger state (sections 3-4). Each lands
  in a different family (tem/tel/ter/tec) with a different
  applied/forwarded/fee consequence; none is interchangeable.
  **verified** (cases cited above)
- Creation/destruction: net positive, net destroyed beyond fee,
  deleted-channel/escrow after-side double counting, non-native
  escrow counted, 64-bit wrap (section 3). **verified**
- Reserve: one drop below `reserve(ownerCount + 1)` fails the gate
  while equality passes (section 5). **verified**
- Invariant escalation: first failure tec (fee claim survives),
  second failure tef (nothing applied, nothing included), exception
  treated as failure (sections 2, 6). **verified**
- Consequence edges: tec under retry not applied, tec fail-hard
  discarded, special tec applied under retry, metadata cap exact
  boundary, reset fee capped at balance, missing payer on reset
  (section 6). **verified**

## 8. What this pack does not establish

- Live behaviour of any node, amendment state, or configured fee
  settings: **unproven**.
- The 20 invariant checkers beyond TransactionFeeCheck,
  XRPNotCreated, XRPBalanceChecks, NoBadOffers, and
  AccountRootsNotDeleted are listed and dispatched as cited, but
  their individual rules are **documented-only** here, not modelled.
- Load-based minimum-fee scaling, signature and multisign quorum
  checking, sequence/ticket consumption rules, and metadata
  generation: **documented-only** where cited, otherwise
  **unproven**.
- Constants digest: `constants_canonical_sha256` in
  `logs/harness.json` is the full SHA-256 of the canonical JSON of
  the modelled constants; the harness recomputes it from a
  key-reversed copy in `constants_canonical_sha256_full`.
  **verified**
