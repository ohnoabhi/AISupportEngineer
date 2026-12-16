# Refund delay

Find the checkout using the reference in the ticket. Confirm it belongs to the requester, then compare the order, payment and log timestamps. Use the incident history to check for a service issue that overlaps the event time.

## Refund processing

Check for a refund pending payment and the **refund_submitted** event from payments. Confirm refund submission and explain that settlement is pending. Escalate if it exceeds the published processing window.

## Refund rejected

Check for a captured payment and the **refund_request_rejected** event from payments. Verify the provider rejection and escalate to payments operations for review before attempting another refund.

Record the identifiers and timestamps that support your conclusion. If the records disagree, request an operations review.
