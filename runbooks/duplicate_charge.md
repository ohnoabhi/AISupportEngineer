# Duplicate charge

Find the checkout using the reference in the ticket. Confirm it belongs to the requester, then compare the order, payment and log timestamps. Use the incident history to check for a service issue that overlaps the event time.

## Duplicate capture

Check for a captured payment and the **second_capture_recorded** event from payments. Check for two distinct captures on the same checkout. Escalate the extra capture for reconciliation and an approved reversal.

## Authorization and capture

Check for a captured payment and the **hold_release_pending** event from payments. Separate the authorization hold from the captured payment. Explain the distinction and check again if both entries settle.

Record the identifiers and timestamps that support your conclusion. If the records disagree, request an operations review.
