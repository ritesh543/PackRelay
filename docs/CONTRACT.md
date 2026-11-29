# Contract API

One source file, [pack_relay.py](../contracts/pack_relay.py), deploys with zero constructor arguments. IDs start at zero. The `get_*` and `counts` methods return JSON strings.

| Method | Caller | Result |
| --- | --- | --- |
| `count()`, `counts()` | Anyone | Number of orders or all record counts. |
| `get_order(order_id)`, `get_lot(lot_id)` | Anyone | Current record and packs unallocated. |
| `get_review(review_id)`, `get_reservation(reservation_id)`, `get_delivery(delivery_id)` | Anyone | The stored decision, allocation or receipt. |
| `preview(order_spec_json, lot_spec_json)` | Anyone | Assessment JSON. Use an RPC simulation for a preview without recording it. |
| `open_order(order_ref, requested_packs, order_spec_json)` | Buyer | New order ID. |
| `revise_order(order_id, expected_revision, order_spec_json)` | Order buyer | New revision number. Requires an open order with zero held and zero received packs. |
| `close_order(order_id)` | Order buyer | Close the remaining demand after all holds resolve. |
| `list_lot(lot_ref, listed_packs, lot_spec_json)` | Supplier | New lot ID. The listing fixes the specification and initial quantity. |
| `retire_lot(lot_id)` | Lot supplier | Withdraw the lot after all holds resolve. |
| `review_lot(order_id, lot_id, expected_revision)` | Order buyer | One review ID per order, revision and lot. Buyer and supplier wallets must differ. |
| `reserve(review_id, reservation_ref, packs)` | Order buyer | Allocation ID for a passed review on the current revision. |
| `report_dispatch(reservation_id, dispatch_ref, shipped_packs, proof_sha256)` | Lot supplier | Pending delivery ID for packs already held. |
| `receive(delivery_id, accepted_packs)` | Order buyer | Accepted count from zero through the shipped quantity. |
| `release_unshipped(reservation_id)` | Order buyer or lot supplier | Release remaining held packs. Resolve any pending dispatch first. |

## Specifications and evidence

The order takes `inner_mm` with inclusive `length`, `width` and `height` pairs, `units_per_pack`, and one to six `requirements` strings. The lot takes exact millimetre values on the same axes, `units_per_pack`, and one to twelve `evidence` strings. Each JSON string is limited to 7,000 characters. Both inputs allow dimensions and pack sizes from 1 through 10,000. Orders and lots take quantities from 1 through 1,000,000 packs. Length and width are named axes.

A numerical mismatch returns a list of failed fields. A review with matching dimensions and pack size returns an ordered `checks` array. `MET` means the supplier's text explicitly supports the requirement. `CONFLICT` identifies an explicit contradiction. Both use a zero-based evidence index. `UNKNOWN` uses index `-1`. Qualification requires a `MET` result for every requirement. The validator independently reproduces the full result, including the chosen evidence indices.

The supplier supplies the lot specification and dispatch document's SHA-256. The buyer supplies the requirements and accepted quantities. Validators interpret the submitted text. Measuring physical items and establishing the provenance of dispatch documents remain the parties' responsibility. Text and records submitted to the contract are public.

## Reservations and receipts

Each order conserves `requested = unallocated + held + received`. Each lot conserves `listed = unallocated + held + dispatched`. Each reservation conserves `reserved = held + dispatched + released`. A pending dispatch remains part of held stock until receipt.

A receipt subtracts every shipped pack from held stock and adds that quantity to the lot's dispatched total. It adds only accepted packs to the order's received total. The difference becomes unallocated order demand so a buyer can source replacement packs. The lot's accepted count remains available alongside its dispatched count.

References are case-insensitive ASCII and scoped by buyer for orders, supplier for lots and shipments, and order ID for reservations. A replay with the same fields returns the earlier ID. Changing the data behind an existing reference fails. Receiving an earlier receipt with the same quantity returns the existing count. Released and received quantities can each be applied only once.

```mermaid
flowchart TD
    A["Buyer criteria and supplier lot"] --> B{"Dimensions and pack size match?"}
    B -- Yes --> C["Validators check cited evidence"]
    B -- No --> G["Lot ineligible"]
    C --> D{"All criteria met?"}
    D -- Yes --> E["Buyer reserves available packs"]
    D -- No --> G
    E --> F["Supplier records dispatch"]
    F --> H["Buyer records receipt"]
    E --> I["Release unshipped packs"]
```
