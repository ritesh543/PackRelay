import json

import pytest


ORDER = {
    "inner_mm": {"length": [295, 305], "width": [195, 205], "height": [98, 102]},
    "units_per_pack": 10,
    "requirements": ["Plain exterior without preprinted branding.", "Folds flat by hand."],
}
LOT = {
    "inner_mm": {"length": 300, "width": 200, "height": 100},
    "units_per_pack": 10,
    "evidence": ["Plain exterior without preprinted branding.", "Folds flat by hand."],
}
MET = [{"decision": "MET", "line": 0}, {"decision": "MET", "line": 1}]
DIGEST = "a" * 64
ALT_DIGEST = "b" * 64


def set_checks(vm, checks):
    vm.clear_mocks()
    vm.mock_llm("(?s).*PACKAGING_REVIEW.*", json.dumps({"checks": checks}))


def spec(**updates):
    return json.dumps({**ORDER, **updates})


def lot_spec(**updates):
    return json.dumps({**LOT, **updates})


def test_preview_binds_each_decision_and_evidence_index(relay, direct_vm):
    set_checks(direct_vm, MET)
    report = json.loads(relay.preview(spec(), lot_spec()))
    assert report == {"qualified": True, "numeric_failures": [], "checks": MET}
    assert direct_vm.run_validator()
    same_pass_different_evidence = json.dumps(
        [{"decision": "MET", "line": 1}, {"decision": "MET", "line": 1}],
        sort_keys=True,
        separators=(",", ":"),
    )
    assert not direct_vm.run_validator(leader_result=same_pass_different_evidence)
    assert not direct_vm.run_validator(leader_result="[]")
    assert not direct_vm.run_validator(leader_error=Exception("leader failed"))
    set_checks(direct_vm, [{"decision": "UNKNOWN", "line": -1}, MET[1]])
    assert not direct_vm.run_validator()
    assert json.loads(relay.counts()) == {
        "orders": 0, "lots": 0, "reviews": 0, "reservations": 0, "deliveries": 0,
    }


@pytest.fixture
def approved(relay, direct_vm, direct_bob):
    order_id = relay.open_order("order-1", 12, spec())
    with direct_vm.prank(direct_bob):
        lot_id = relay.list_lot("lot-1", 20, lot_spec())
    set_checks(direct_vm, MET)
    review_id = relay.review_lot(order_id, lot_id, 1)
    return order_id, lot_id, review_id


def test_numeric_limits_cannot_be_overridden_by_evidence(relay):
    oversize = lot_spec(inner_mm={"length": 306, "width": 200, "height": 100}, units_per_pack=20)
    report = json.loads(relay.preview(spec(), oversize))
    assert report == {"qualified": False, "numeric_failures": ["length", "units_per_pack"], "checks": []}


def test_dimension_ranges_are_inclusive(relay, direct_vm):
    set_checks(direct_vm, MET)
    at_limits = lot_spec(inner_mm={"length": 295, "width": 205, "height": 102})
    assert json.loads(relay.preview(spec(), at_limits))["qualified"]


@pytest.mark.parametrize(
    ("order_json", "message"),
    [
        ("[]", "invalid order fields"),
        (spec(units_per_pack=True), "units per pack must be an integer"),
        (spec(requirements=["same", "same"]), "duplicate requirement"),
        (spec(inner_mm={"length": [10, 9], "width": [1, 2], "height": [3, 4]}), "length maximum"),
        ('{"inner_mm":{}, "units_per_pack":10, "units_per_pack":20, "requirements":[]}', "duplicate JSON field"),
    ],
)
def test_invalid_order_spec_does_not_create_record(relay, order_json, message):
    with pytest.raises(Exception, match=message):
        relay.open_order("test", 12, order_json)
    assert relay.count() == 0


@pytest.mark.parametrize(
    ("checks", "message"),
    [
        ([MET[0]], "wrong model check count"),
        ([{"decision": "APPROVE", "line": 0}, MET[1]], "invalid model decision"),
        ([{"decision": "MET", "line": 99}, MET[1]], "evidence line"),
        ([{"decision": "MET", "line": True}, MET[1]], "evidence line"),
        ([{"decision": "UNKNOWN", "line": 0}, MET[1]], "unknown evidence line"),
    ],
)
def test_invalid_model_result_cannot_create_review(relay, direct_vm, direct_bob, checks, message):
    order = relay.open_order("order", 2, spec())
    with direct_vm.prank(direct_bob):
        lot = relay.list_lot("stock", 2, lot_spec())
    set_checks(direct_vm, checks)
    with pytest.raises(Exception, match=message):
        relay.review_lot(order, lot, 1)
    assert json.loads(relay.counts())["reviews"] == 0
    set_checks(direct_vm, MET)
    assert relay.review_lot(order, lot, 1) == 0


@pytest.mark.parametrize("check", [{"decision": "CONFLICT", "line": 0}, {"decision": "UNKNOWN", "line": -1}])
def test_nonmatching_clause_blocks_reservation(relay, direct_vm, direct_bob, check):
    order = relay.open_order("order", 4, spec())
    with direct_vm.prank(direct_bob):
        lot = relay.list_lot("stock", 5, lot_spec())
    set_checks(direct_vm, [check, MET[1]])
    review = relay.review_lot(order, lot, 1)
    report = json.loads(relay.get_review(review))
    assert report["checks"][0] == check and report["qualified"] is False
    with pytest.raises(Exception, match="did not qualify"):
        relay.reserve(review, "reserve", 1)
    assert json.loads(relay.get_order(order))["held_packs"] == 0


def test_references_are_idempotent_and_change_is_rejected(relay, direct_vm, direct_bob, approved):
    order, lot, review = approved
    direct_vm.clear_mocks()
    assert relay.open_order("ORDER-1", 12, spec()) == order
    assert relay.review_lot(order, lot, 1) == review
    with pytest.raises(Exception, match="order reference"):
        relay.open_order("order-1", 13, spec())
    with direct_vm.prank(direct_bob):
        assert relay.list_lot("LOT-1", 20, lot_spec()) == lot
        with pytest.raises(Exception, match="lot reference"):
            relay.list_lot("lot-1", 21, lot_spec())
    hold = relay.reserve(review, "hold-1", 8)
    assert relay.reserve(review, "HOLD-1", 8) == hold
    with pytest.raises(Exception, match="reservation reference"):
        relay.reserve(review, "hold-1", 7)
    assert json.loads(relay.get_order(order))["held_packs"] == 8
    assert json.loads(relay.get_lot(lot))["held_packs"] == 8


def test_stale_approval_and_active_holds_block_revision(relay, direct_vm, approved):
    order, lot, review = approved
    hold = relay.reserve(review, "first", 2)
    revised = spec(requirements=["Folds flat by hand."])
    with pytest.raises(Exception, match="no held or received"):
        relay.revise_order(order, 1, revised)
    with pytest.raises(Exception, match="release or receive"):
        relay.close_order(order)
    assert relay.release_unshipped(hold) == 2
    assert relay.release_unshipped(hold) == 2
    assert relay.revise_order(order, 1, revised) == 2
    with pytest.raises(Exception, match="stale order revision"):
        relay.review_lot(order, lot, 1)
    with pytest.raises(Exception, match="stale lot review"):
        relay.reserve(review, "stale", 1)
    set_checks(direct_vm, [{"decision": "MET", "line": 1}])
    fresh = relay.review_lot(order, lot, 2)
    relay.reserve(fresh, "new", 1)
    record = json.loads(relay.get_order(order))
    assert record["specs"][0]["requirements"] == ORDER["requirements"]
    assert record["held_packs"] == 1 and record["revision"] == 2


def test_different_buyers_compete_for_same_lot(relay, direct_vm, direct_bob, direct_charlie, approved):
    order, lot, review = approved
    hold = relay.reserve(review, "hold-1", 12)
    with direct_vm.prank(direct_charlie):
        other = relay.open_order("order-1", 14, spec())
        other_review = relay.review_lot(other, lot, 1)
        with pytest.raises(Exception, match="unallocated lot stock"):
            relay.reserve(other_review, "hold-1", 9)
        with pytest.raises(Exception, match="only buyer or supplier"):
            relay.release_unshipped(hold)
        relay.reserve(other_review, "hold-1", 8)
    record = json.loads(relay.get_lot(lot))
    assert record["held_packs"] == 20 and record["unallocated_packs"] == 0
    assert json.loads(relay.get_order(other))["unallocated_packs"] == 6


def test_order_fulfilled_with_lots_from_two_suppliers(relay, direct_vm, direct_bob, direct_charlie, approved):
    order, lot, review = approved
    with direct_vm.prank(direct_charlie):
        second_lot = relay.list_lot("lot-1", 20, lot_spec())
    second_review = relay.review_lot(order, second_lot, 1)
    first_hold = relay.reserve(review, "first", 5)
    with pytest.raises(Exception, match="unallocated order demand"):
        relay.reserve(second_review, "second", 8)
    second_hold = relay.reserve(second_review, "second", 7)
    with direct_vm.prank(direct_bob):
        first_delivery = relay.report_dispatch(first_hold, "shipment", 5, DIGEST)
    with direct_vm.prank(direct_charlie):
        second_delivery = relay.report_dispatch(second_hold, "shipment", 7, ALT_DIGEST)
    relay.receive(first_delivery, 5)
    assert json.loads(relay.get_order(order))["state"] == "OPEN"
    relay.receive(second_delivery, 7)
    record = json.loads(relay.get_order(order))
    assert record["state"] == "FULFILLED" and record["received_packs"] == 12
    assert record["unallocated_packs"] == record["held_packs"] == 0
    with pytest.raises(Exception, match="order is closed"):
        relay.reserve(review, "extra", 1)


def test_rejected_packs_restore_order_demand_without_restocking(relay, direct_vm, direct_bob, approved):
    order, lot, review = approved
    hold = relay.reserve(review, "hold", 10)
    with direct_vm.prank(direct_bob):
        first = relay.report_dispatch(hold, "first", 4, DIGEST)
        assert relay.report_dispatch(hold, "FIRST", 4, DIGEST) == first
        with pytest.raises(Exception, match="receive pending"):
            relay.report_dispatch(hold, "second", 1, DIGEST)
        with pytest.raises(Exception, match="receive pending"):
            relay.release_unshipped(hold)
    assert relay.receive(first, 3) == 3
    assert relay.receive(first, 3) == 3
    with pytest.raises(Exception, match="different count"):
        relay.receive(first, 4)
    with pytest.raises(Exception, match="no held or received"):
        relay.revise_order(order, 1, spec(requirements=["Plain."]))
    assert json.loads(relay.get_order(order))["unallocated_packs"] == 3
    assert json.loads(relay.get_lot(lot))["unallocated_packs"] == 10
    with direct_vm.prank(direct_bob):
        second = relay.report_dispatch(hold, "second", 2, ALT_DIGEST)
    assert relay.receive(second, 0) == 0
    assert relay.release_unshipped(hold) == 4
    reservation = json.loads(relay.get_reservation(hold))
    assert reservation["reserved_packs"] == reservation["dispatched_packs"] + reservation["released_packs"]
    stock = json.loads(relay.get_lot(lot))
    assert stock["unallocated_packs"] == 14 and stock["accepted_packs"] == 3
    assert json.loads(relay.get_order(order))["unallocated_packs"] == 9
    relay.close_order(order)
    assert json.loads(relay.get_order(order))["state"] == "CLOSED"


def test_wrong_roles_and_impossible_counts_cannot_change_workflow(relay, direct_vm, direct_bob, approved):
    order, lot, review = approved
    with direct_vm.prank(direct_bob), pytest.raises(Exception, match="only order buyer"):
        relay.reserve(review, "hold", 4)
    hold = relay.reserve(review, "hold", 4)
    with pytest.raises(Exception, match="only lot supplier"):
        relay.report_dispatch(hold, "dispatch", 4, DIGEST)
    with direct_vm.prank(direct_bob):
        with pytest.raises(Exception, match="exceeds held packs"):
            relay.report_dispatch(hold, "dispatch", 5, DIGEST)
        with pytest.raises(Exception, match="invalid dispatch proof"):
            relay.report_dispatch(hold, "dispatch", 1, "invalid")
        with pytest.raises(Exception, match="release or receive"):
            relay.retire_lot(lot)
        delivery = relay.report_dispatch(hold, "dispatch", 4, DIGEST)
        with pytest.raises(Exception, match="only order buyer"):
            relay.receive(delivery, 4)
    with pytest.raises(Exception, match="accepted packs must be"):
        relay.receive(delivery, 5)
    assert json.loads(relay.get_delivery(delivery))["state"] == "PENDING"
    assert json.loads(relay.get_order(order))["held_packs"] == 4


def test_dispatch_reference_cannot_be_reused_on_another_reservation(relay, direct_vm, direct_bob, approved):
    order, lot, review = approved
    first = relay.reserve(review, "first", 2)
    second = relay.reserve(review, "second", 3)
    with direct_vm.prank(direct_bob):
        relay.report_dispatch(first, "x", 2, DIGEST)
        with pytest.raises(Exception, match="dispatch reference"):
            relay.report_dispatch(second, "x", 2, DIGEST)
    assert json.loads(relay.counts())["deliveries"] == 1
    assert json.loads(relay.get_reservation(second))["pending_delivery_id"] == -1


def test_supplier_can_retire_only_unencumbered_stock(relay, direct_vm, direct_bob, approved):
    order, lot, review = approved
    hold = relay.reserve(review, "hold", 3)
    with pytest.raises(Exception, match="only lot supplier"):
        relay.retire_lot(lot)
    with direct_vm.prank(direct_bob):
        assert relay.release_unshipped(hold) == 3
        relay.retire_lot(lot)
    assert json.loads(relay.get_lot(lot))["state"] == "RETIRED"
    with pytest.raises(Exception, match="lot is retired"):
        relay.reserve(review, "other", 1)


def test_lot_owner_cannot_review_for_own_order(relay):
    order = relay.open_order("order", 2, spec())
    lot = relay.list_lot("lot", 2, lot_spec())
    with pytest.raises(Exception, match="buyer and supplier must differ"):
        relay.review_lot(order, lot, 1)
    assert json.loads(relay.counts())["reviews"] == 0
