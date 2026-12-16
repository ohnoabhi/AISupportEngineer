# Delivery delay

Find the checkout using the reference in the ticket. Confirm it belongs to the requester, then compare the order, payment and log timestamps. Use the incident history to check for a service issue that overlaps the event time.

## Carrier scan stalled

Check for a captured payment and the **carrier_scan_overdue** event from shipping. Confirm the handoff and latest carrier scan. Open a carrier trace if the delivery window has passed.

## Warehouse backlog

Check for a captured payment and the **dispatch_queue_aged** event from fulfillment. Check the dispatch queue and revised ship date. Escalate to fulfillment when the promised window has passed.

Record the identifiers and timestamps that support your conclusion. If the records disagree, request an operations review.
