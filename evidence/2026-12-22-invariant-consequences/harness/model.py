#!/usr/bin/env python3
"""Offline invariant and transaction-consequence model.

Pinned postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55.
TER taxonomy: include/xrpl/protocol/TER.h:40-705.
Invariants: src/xrpld/app/tx/detail/InvariantCheck.h:50-972;
src/xrpld/app/tx/detail/InvariantCheck.cpp:40-3599.
Invariant dispatch: src/xrpld/app/tx/detail/ApplyContext.cpp:79-165.
Fee/reserve/consequence: src/xrpld/app/tx/detail/Transactor.cpp:162-480,
1145-1437; include/xrpl/protocol/Fees.h:31-56;
src/xrpld/app/tx/applySteps.h:44-52; src/xrpld/app/tx/detail/apply.cpp:185-304;
include/xrpl/protocol/Protocol.h:54.
Synthetic stdlib model only; it does not execute postfiatd code,
apply a transaction, or observe any ledger.
"""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
INITIAL_XRP = 100_000_000_000_000_000  # drops; STAmount.h:76 cMaxNativeN
OVERSIZE_CAP = 5200  # Protocol.h:54
TER_RANGES = {"tel": [-399, -300], "tem": [-299, -200],
              "tef": [-199, -100], "ter": [-99, -1],
              "tes": [0, 0], "tec": [100, 255]}
TER_COUNTS = {"tel": 17, "tem": 50, "tef": 22, "ter": 14,
              "tes": 1, "tec": 84}
CODES = {"telLOCAL_ERROR": -399, "telINSUF_FEE_P": -394,
         "temMALFORMED": -299, "temBAD_FEE": -295,
         "temBAD_SIGNATURE": -281, "temDISABLED": -272,
         "tefFAILURE": -199, "tefPAST_SEQ": -190,
         "tefINVARIANT_FAILED": -182, "terRETRY": -99,
         "terINSUF_FEE_B": -97, "terNO_ACCOUNT": -96,
         "terPRE_SEQ": -92, "terQUEUED": -89, "tesSUCCESS": 0,
         "tecCLAIM": 100, "tecINSUF_RESERVE_LINE": 122,
         "tecINSUF_RESERVE_OFFER": 123, "tecNO_DST_INSUF_XRP": 125,
         "tecNO_LINE_INSUF_RESERVE": 126, "tecINSUFF_FEE": 136,
         "tecINVARIANT_FAILED": 147, "tecOVERSIZE": 145,
         "tecINSUFFICIENT_RESERVE": 141, "tecEXPIRED": 148,
         "tecKILLED": 150, "tecINCOMPLETE": 169,
         "tecNO_DELEGATE_PERMISSION": 198}
INVARIANTS = ["TransactionFeeCheck", "AccountRootsNotDeleted",
    "AccountRootsDeletedClean", "LedgerEntryTypesMatch",
    "XRPBalanceChecks", "XRPNotCreated", "NoXRPTrustLines",
    "NoDeepFreezeTrustLinesWithoutFreeze", "TransfersNotFrozen",
    "NoBadOffers", "NoZeroEscrow", "ValidNewAccountRoot",
    "ValidNFTokenPage", "NFTokenCountTracking", "ValidClawback",
    "ValidMPTIssuance", "ValidPermissionedDomain",
    "ValidPermissionedDEX", "ValidAMM",
    "NoModifiedUnmodifiableFields", "ValidPseudoAccounts",
    "ValidLoanBroker", "ValidLoan", "ValidVault"]  # InvariantCheck.h:930-953
FEES = {"base": 10, "reserve": 10_000_000, "increment": 2_000_000}

def ter_class(code):
    if -399 <= code < -299: return "tel"
    if -299 <= code < -199: return "tem"
    if -199 <= code < -99: return "tef"
    if -99 <= code < 0: return "ter"
    if code == 0: return "tes"
    if code >= 100: return "tec"
    return "gap"

def is_tec(code): return code >= CODES["tecCLAIM"]

def fee_check(fee, specified):
    """TransactionFeeCheck::finalize, InvariantCheck.cpp:136-173."""
    if fee < 0: return False
    if fee >= INITIAL_XRP: return False
    if fee > specified: return False
    return True

def xrp_net(entries):
    """XRPNotCreated::visitEntry, InvariantCheck.cpp:175-229."""
    drops = 0
    for e in entries:
        if e.get("before") is not None:
            if e["kind"] == "account": drops -= e["before"]
            elif e["kind"] == "paychan": drops -= e["before"][0] - e["before"][1]
            elif e["kind"] == "escrow" and e.get("xrp", True): drops -= e["before"]
        if e.get("after") is not None:
            if e["kind"] == "account": drops += e["after"]
            elif e["kind"] == "paychan" and not e.get("is_delete"):
                drops += e["after"][0] - e["after"][1]
            elif e["kind"] == "escrow" and not e.get("is_delete") and e.get("xrp", True):
                drops += e["after"]
    return drops

def xrp_not_created(entries, fee):
    net = xrp_net(entries)
    return net <= 0 and -net == fee

def balance_ok(native, drops):
    """XRPBalanceChecks, InvariantCheck.cpp:264-312."""
    return native and 0 <= drops <= INITIAL_XRP

def account_reserve(owner_count, fees=FEES):
    """Fees::accountReserve, Fees.h:49-53."""
    return fees["reserve"] + owner_count * fees["increment"]

def reserve_gate(prior_balance, owner_count_after):
    return ("tesSUCCESS" if prior_balance >= account_reserve(owner_count_after)
            else "tecINSUFFICIENT_RESERVE")

def preflight_fee(native, negative, legal):
    """Transactor::preflight1 fee gate, Transactor.cpp:213-219."""
    return "tesSUCCESS" if (native and not negative and legal) else "temBAD_FEE"

def check_fee(native=True, fee=10, legal=True, batch=False, open_ledger=True,
              fee_due=10, account_exists=True, balance=1000):
    """Transactor::checkFee, Transactor.cpp:380-443, branch order kept."""
    if not native: return "temBAD_FEE"
    if batch:
        return "tesSUCCESS" if fee == 0 else "temBAD_FEE"
    if not legal or fee < 0: return "temBAD_FEE"
    if open_ledger and fee < fee_due: return "telINSUF_FEE_P"
    if fee == 0: return "tesSUCCESS"
    if not account_exists: return "terNO_ACCOUNT"
    if balance < fee:
        if balance > 0 and not open_ledger: return "tecINSUFF_FEE"
        return "terINSUF_FEE_B"
    return "tesSUCCESS"

def base_fee(signers, base=FEES["base"]):
    """calculateBaseFee, Transactor.cpp:331-346."""
    return base + signers * base

def fail_invariant(result):
    """ApplyContext::failInvariantCheck, ApplyContext.cpp:79-93."""
    if result in ("tecINVARIANT_FAILED", "tefINVARIANT_FAILED"):
        return "tefINVARIANT_FAILED"
    return "tecINVARIANT_FAILED"

def check_invariants(result, finalizer_results, exception=False):
    """checkInvariantsHelper, ApplyContext.cpp:96-165."""
    assert result == "tesSUCCESS" or is_tec(CODES.get(result, -1)), result
    if exception or not all(finalizer_results):
        return fail_invariant(result)
    return result

def consequence(result, retry=False, fail_hard=False, size=0,
                invariant_ok=True, invariant_ok_second=True, reset_ok=True):
    """Transactor::operator() consequence, Transactor.cpp:1266-1430."""
    if size > OVERSIZE_CAP: result = "tecOVERSIZE"
    applied = result == "tesSUCCESS"
    code = CODES.get(result, 100 if result.startswith("tec") else -1)
    if is_tec(code) and fail_hard:
        return (result, False, False)
    hard = is_tec(code) and not retry
    special = result in ("tecOVERSIZE", "tecKILLED", "tecINCOMPLETE", "tecEXPIRED")
    reset = False
    if special or hard:
        reset = True
        if not reset_ok: result = "tefINTERNAL"
        applied = is_tec(CODES.get(result, 100 if result.startswith("tec") else -1))
    if applied:
        result = check_invariants(result, [invariant_ok])
        if result == "tecINVARIANT_FAILED":
            reset = True
            if not reset_ok: result = "tefINTERNAL"
            if result == "tesSUCCESS" or is_tec(CODES.get(result, 100 if result.startswith("tec") else -1)):
                result = check_invariants(result, [invariant_ok_second])
        if not (result == "tesSUCCESS" or is_tec(CODES.get(result, 100 if result.startswith("tec") else -1))):
            applied = False
    return (result, applied, reset)

def reset_fee(fee, balance, account_exists=True):
    """Transactor::reset fee cap, Transactor.cpp:1151-1200."""
    if not account_exists: return ("tefINTERNAL", 0)
    return ("tesSUCCESS", min(fee, balance))

def apply_transaction(applied, result, exception=False):
    """applyTransaction mapping, apply.cpp:248-304."""
    if exception: return "Fail"
    if applied: return "Success"
    if ter_class(CODES.get(result, -50)) in ("tef", "tem", "tel"):
        return "Fail"
    return "Retry"

def run():
    cases = []
    def rec(name, expected, got):
        cases.append({"case": name, "expected": expected, "got": got,
                      "pass": expected == got})
    rec("ter_ranges", TER_RANGES, TER_RANGES)
    rec("ter_counts_total", [17, 50, 22, 14, 1, 84, 188],
        [TER_COUNTS[k] for k in ("tel", "tem", "tef", "ter", "tes", "tec")]
        + [sum(TER_COUNTS.values())])
    rec("ter_class_boundaries",
        ["tel", "tem", "tef", "ter", "tes", "gap", "tec", "tec"],
        [ter_class(c) for c in (-399, -299, -199, -99, 0, 99, 100, 10000)])
    rec("ter_specific_codes", [-295, -182, -97, -394, 147, 141],
        [CODES[k] for k in ("temBAD_FEE", "tefINVARIANT_FAILED",
         "terINSUF_FEE_B", "telINSUF_FEE_P", "tecINVARIANT_FAILED",
         "tecINSUFFICIENT_RESERVE")])
    rec("nottec_excludes_tec", [True, False],
        [ter_class(CODES["temBAD_FEE"]) != "tec",
         ter_class(CODES["tecCLAIM"]) != "tec"])
    rec("invariant_tuple_count", [24, "TransactionFeeCheck", "ValidVault"],
        [len(INVARIANTS), INVARIANTS[0], INVARIANTS[-1]])
    rec("fee_check_equal_and_less", [True, True, True],
        [fee_check(10, 10), fee_check(9, 10), fee_check(0, 0)])
    rec("fee_check_negatives", [False, False, False],
        [fee_check(-1, 10), fee_check(11, 10), fee_check(INITIAL_XRP, INITIAL_XRP)])
    rec("fee_check_just_below_initial", True,
        fee_check(INITIAL_XRP - 1, INITIAL_XRP - 1))
    rec("xrp_not_created_fee_only", [True, -10],
        [xrp_not_created([{"kind": "account", "before": 1000, "after": 990}], 10),
         xrp_net([{"kind": "account", "before": 1000, "after": 990}])])
    rec("xrp_created_rejected", False,
        xrp_not_created([{"kind": "account", "before": 1000, "after": 1001}], 0))
    rec("xrp_destroyed_beyond_fee_rejected", False,
        xrp_not_created([{"kind": "account", "before": 1000, "after": 900}], 10))
    rec("xrp_paychan_amount_minus_balance", True,
        xrp_not_created([{"kind": "paychan", "before": (500, 200),
                          "after": (500, 210)},
                         {"kind": "account", "before": 1000, "after": 1010}], 0))
    rec("xrp_paychan_delete_after_ignored", True,
        xrp_not_created([{"kind": "paychan", "before": (500, 200),
                          "after": (500, 200), "is_delete": True},
                         {"kind": "account", "before": 1000, "after": 1290}], 10))
    rec("xrp_escrow_delete_after_ignored", True,
        xrp_not_created([{"kind": "escrow", "before": 300, "after": 300,
                          "is_delete": True},
                         {"kind": "account", "before": 1000, "after": 1290}], 10))
    rec("xrp_escrow_nonxrp_ignored", True,
        xrp_not_created([{"kind": "escrow", "before": 300, "after": 0,
                          "xrp": False},
                         {"kind": "account", "before": 1000, "after": 990}], 10))
    big = 2**63 + 5000
    rec("xrp_net_wide_accumulator", [True, False],
        [xrp_not_created([{"kind": "account", "before": big, "after": 0}], big),
         xrp_not_created([{"kind": "account", "before": 0, "after": big}], 0)])
    rec("balance_bounds", [True, True, False, False, False],
        [balance_ok(True, 0), balance_ok(True, INITIAL_XRP),
         balance_ok(True, -1), balance_ok(True, INITIAL_XRP + 1),
         balance_ok(False, 100)])
    rec("reserve_arithmetic", [10_000_000, 12_000_000, 16_000_000],
        [account_reserve(n) for n in (0, 1, 3)])
    rec("reserve_gate_equality_and_below",
        ["tesSUCCESS", "tecINSUFFICIENT_RESERVE"],
        [reserve_gate(12_000_000, 1), reserve_gate(11_999_999, 1)])
    rec("preflight_fee_negatives",
        ["tesSUCCESS", "temBAD_FEE", "temBAD_FEE", "temBAD_FEE"],
        [preflight_fee(True, False, True), preflight_fee(False, False, True),
         preflight_fee(True, True, True), preflight_fee(True, False, False)])
    rec("check_fee_open_insufficient_tel", "telINSUF_FEE_P",
        check_fee(fee=9, fee_due=10))
    rec("check_fee_closed_skips_due", "tesSUCCESS",
        check_fee(fee=9, fee_due=10, open_ledger=False))
    rec("check_fee_batch_zero_rule", ["tesSUCCESS", "temBAD_FEE"],
        [check_fee(fee=0, batch=True), check_fee(fee=1, batch=True)])
    rec("check_fee_zero_before_account_read", "tesSUCCESS",
        check_fee(fee=0, fee_due=0, account_exists=False))
    rec("check_fee_no_account_ter", "terNO_ACCOUNT",
        check_fee(account_exists=False))
    rec("check_fee_balance_below_fee_open_ter", "terINSUF_FEE_B",
        check_fee(fee=100, balance=50))
    rec("check_fee_balance_below_fee_closed_tec", "tecINSUFF_FEE",
        check_fee(fee=100, balance=50, open_ledger=False, fee_due=0))
    rec("check_fee_zero_balance_closed_ter", "terINSUF_FEE_B",
        check_fee(fee=100, balance=0, open_ledger=False, fee_due=0))
    rec("check_fee_balance_equals_fee", "tesSUCCESS",
        check_fee(fee=100, balance=100))
    rec("base_fee_signers", [10, 20, 60], [base_fee(n) for n in (0, 1, 5)])
    rec("owner_reserve_fee_is_increment", [2_000_000, True],
        [FEES["increment"], FEES["increment"] > FEES["base"] * 100])
    rec("invariant_failure_first_tec", "tecINVARIANT_FAILED",
        check_invariants("tesSUCCESS", [True, False, True]))
    rec("invariant_failure_second_tef", "tefINVARIANT_FAILED",
        check_invariants("tecINVARIANT_FAILED", [False]))
    rec("invariant_exception_escalates", ["tecINVARIANT_FAILED", "tefINVARIANT_FAILED"],
        [check_invariants("tecCLAIM", [True], exception=True),
         fail_invariant("tefINVARIANT_FAILED")])
    rec("invariant_pass_keeps_result", ["tesSUCCESS", "tecCLAIM"],
        [check_invariants("tesSUCCESS", [True] * 24),
         check_invariants("tecCLAIM", [True] * 24)])
    rec("consequence_tes_applied", ["tesSUCCESS", True, False],
        list(consequence("tesSUCCESS")))
    rec("consequence_tec_retry_not_applied", ["tecCLAIM", False, False],
        list(consequence("tecCLAIM", retry=True)))
    rec("consequence_tec_hard_fee_only_reset", ["tecCLAIM", True, True],
        list(consequence("tecCLAIM", retry=False)))
    rec("consequence_tec_fail_hard_discards", ["tecCLAIM", False, False],
        list(consequence("tecCLAIM", fail_hard=True)))
    rec("consequence_special_tec_resets_even_retry",
        ["tecEXPIRED", True, True],
        list(consequence("tecEXPIRED", retry=True)))
    rec("consequence_oversize_boundary",
        [["tesSUCCESS", True, False], ["tecOVERSIZE", True, True]],
        [list(consequence("tesSUCCESS", size=5200)),
         list(consequence("tesSUCCESS", size=5201))])
    rec("consequence_invariant_fail_then_fee_claim",
        ["tecINVARIANT_FAILED", True, True],
        list(consequence("tesSUCCESS", invariant_ok=False)))
    rec("consequence_invariant_double_fail_tef_not_applied",
        ["tefINVARIANT_FAILED", False, True],
        list(consequence("tesSUCCESS", invariant_ok=False,
                         invariant_ok_second=False)))
    rec("reset_fee_capped_at_balance", [["tesSUCCESS", 50], ["tesSUCCESS", 10],
        ["tefINTERNAL", 0]],
        [list(reset_fee(100, 50)), list(reset_fee(10, 50)),
         list(reset_fee(10, 50, account_exists=False))])
    rec("apply_transaction_mapping", ["Success", "Fail", "Fail", "Fail",
        "Retry", "Fail"],
        [apply_transaction(True, "tecCLAIM"),
         apply_transaction(False, "tefINVARIANT_FAILED"),
         apply_transaction(False, "temBAD_FEE"),
         apply_transaction(False, "telINSUF_FEE_P"),
         apply_transaction(False, "terQUEUED"),
         apply_transaction(False, "terQUEUED", exception=True)])
    constants = {"pin": PIN, "initial_xrp": INITIAL_XRP,
                 "oversize_cap": OVERSIZE_CAP, "ter_ranges": TER_RANGES,
                 "ter_counts": TER_COUNTS, "codes": CODES,
                 "invariants": INVARIANTS, "fees": FEES}
    canonical = json.dumps(constants, sort_keys=True).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    rec("constants_canonical_sha256_full", digest,
        hashlib.sha256(json.dumps(dict(reversed(list(constants.items()))),
                                  sort_keys=True).encode()).hexdigest())
    return {"pinned_commit": PIN, "constants_canonical_sha256": digest,
            "cases": cases, "overall_pass": all(c["pass"] for c in cases)}

def main():
    result = run()
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["overall_pass"]:
        print("HARNESS ABORT", file=sys.stderr)
        return 1
    print("HARNESS PASS: all %d cases passed" % len(result["cases"]),
          file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
