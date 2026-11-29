# Split an order across two suppliers

A seller needs 12 packs of plain cartons. The original carton is out of stock. Supplier A can offer 10 packs, and supplier B can offer eight. Both listings describe boxes within the permitted internal dimensions.

Use the order and qualified lot objects in [scenario.json](../examples/scenario.json). In Studio, paste each object as a JSON string for its corresponding argument. Keep the IDs returned by each call and use a distinct account for each participant. The values below are pack counts.

| Participant | Action | Result |
| --- | --- | --- |
| Buyer | `open_order("order-12", 12, order_json)` | The order needs 12 packs. |
| Supplier A | `list_lot("a-stock", 10, lot_json)` | Lists 10 packs. |
| Supplier B | `list_lot("b-stock", 8, lot_json)` | Lists eight packs. |
| Buyer | `review_lot(order_id, lot_id, 1)` for each lot | The checks cite the supplier lines supporting the two criteria. |
| Buyer | `reserve(review_a, "a-hold", 7)`, then `reserve(review_b, "b-hold", 5)` | All 12 packs are held. Neither lot can promise those held quantities to another buyer. |
| Supplier A | `report_dispatch(hold_a, "ship-a-1", 4, proof_digest)` | Four held packs have a pending delivery. |
| Buyer | `receive(delivery_a, 3)` | The order records three accepted packs. One pack becomes unallocated demand. Supplier A's lot records four dispatched packs. |
| Buyer | `reserve(review_b, "b-replacement", 1)` | One extra pack from B covers the rejected pack. |
| Suppliers, then buyer | Dispatch and receive the remaining three packs from A, five from B and one replacement pack from B. | The order becomes `FULFILLED` with 12 accepted packs. |

Use the 64-character hex SHA-256 of a dispatch document as `proof_digest`. For a synthetic local example, use the digest of a dummy receipt.

The scenario also includes an oversized lot and a lot with explicit preprinted branding. Simulating `preview` returns the numerical violation for the first and the conflicting supplier evidence for the second.
