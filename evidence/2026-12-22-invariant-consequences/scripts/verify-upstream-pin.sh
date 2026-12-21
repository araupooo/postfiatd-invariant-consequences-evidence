#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit and verify HEAD + cited lines.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
echo "+ git init $WORK && cd $WORK"
git init -q "$WORK" && cd "$WORK"
echo "+ git remote add origin https://github.com/postfiatorg/postfiatd.git"
git remote add origin https://github.com/postfiatorg/postfiatd.git
echo "+ git fetch --depth 1 origin $PIN"
git fetch -q --depth 1 origin "$PIN"
echo "+ git checkout FETCH_HEAD"
git checkout -q FETCH_HEAD
echo "+ git rev-parse HEAD"
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
echo "+ grep -n tecINVARIANT_FAILED include/xrpl/protocol/TER.h"
grep -n "tecINVARIANT_FAILED" include/xrpl/protocol/TER.h
echo "+ grep -n 'using InvariantChecks' src/xrpld/app/tx/detail/InvariantCheck.h"
grep -n "using InvariantChecks" src/xrpld/app/tx/detail/InvariantCheck.h
echo "+ grep -n TransactionFeeCheck::finalize src/xrpld/app/tx/detail/InvariantCheck.cpp"
grep -n "TransactionFeeCheck::finalize" src/xrpld/app/tx/detail/InvariantCheck.cpp
echo "+ grep -n XRPNotCreated::finalize src/xrpld/app/tx/detail/InvariantCheck.cpp"
grep -n "XRPNotCreated::finalize" src/xrpld/app/tx/detail/InvariantCheck.cpp
echo "+ grep -n failInvariantCheck src/xrpld/app/tx/detail/ApplyContext.cpp"
grep -n "failInvariantCheck" src/xrpld/app/tx/detail/ApplyContext.cpp
echo "+ grep -n Transactor::checkFee src/xrpld/app/tx/detail/Transactor.cpp"
grep -n "Transactor::checkFee" src/xrpld/app/tx/detail/Transactor.cpp
echo "+ grep -n accountReserve include/xrpl/protocol/Fees.h"
grep -n "accountReserve" include/xrpl/protocol/Fees.h
echo "+ grep -n isTecClaimHardFail src/xrpld/app/tx/applySteps.h"
grep -n "isTecClaimHardFail" src/xrpld/app/tx/applySteps.h
echo "+ grep -n oversizeMetaDataCap include/xrpl/protocol/Protocol.h"
grep -n "oversizeMetaDataCap" include/xrpl/protocol/Protocol.h
echo "+ grep -n applyTransaction src/xrpld/app/tx/detail/apply.cpp"
grep -n "applyTransaction" src/xrpld/app/tx/detail/apply.cpp
echo "UPSTREAM PIN CHECK PASS"
