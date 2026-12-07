# Order missing

Find the checkout using the reference in the ticket. Confirm it belongs to the requester, then compare the order, payment and log timestamps. Use the incident history to check for a service issue that overlaps the event time.

## Order write timeout

Check for a captured payment and the **order_commit_retry** event from checkout. Compare the captured payment against the checkout correlation. Inspect the order-write retry before escalating. Avoid another charge.

## Authorization only

Check for an authorized payment and the **authorization_without_capture** event from payments. Confirm there was an authorization without capture. Explain that the pending hold may take time to clear and check before retrying.

Record the identifiers and timestamps that support your conclusion. If the records disagree, request an operations review.
