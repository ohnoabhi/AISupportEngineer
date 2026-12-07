# Payment failed

Find the checkout using the reference in the ticket. Confirm it belongs to the requester, then compare the order, payment and log timestamps. Use the incident history to check for a service issue that overlaps the event time.

## Issuer decline

Check for a declined payment and the **issuer_declined** event from payments. Confirm the decline and suggest another payment method or contacting the card issuer. Never ask for full card details.

## Gateway timeout

Check for a pending payment and the **gateway_response_timeout** event from payments. Verify the gateway status and reconcile the attempt before recommending any retry. Check for correlated gateway incidents.

Record the identifiers and timestamps that support your conclusion. If the records disagree, request an operations review.
