def captured_payment_facts(payments):
    captured_ids = [payment["payment_id"] for payment in payments if payment["status"] == "captured"]
    return {
        "captured_payment_count": len(captured_ids),
        "captured_payment_ids": captured_ids,
    }


def verified_diagnosis(ticket, payment_facts, runbook, ticket_diagnosis):
    captured_count = payment_facts["captured_payment_count"]
    runbook_id = runbook["id"] if runbook else None
    pending_ids = [payment["payment_id"] for payment in ticket["payments"] if payment["status"] == "pending"]
    timeout_ids = [log["log_id"] for log in ticket["logs"] if log["event"] == "gateway_response_timeout"]
    if captured_count == 0 and pending_ids and timeout_ids:
        evidence_ids = pending_ids + timeout_ids
        if runbook_id == "RUNBOOK-gateway-timeout":
            evidence_ids.append(runbook_id)
        return {
            "status": "finding",
            "finding": (
                "The records show a pending payment and a gateway timeout. "
                "No capture was recorded, and the final payment outcome is unknown."
            ),
            "evidence_ids": evidence_ids,
            "action": "reconcile_gateway_payment",
            "next_action": "Verify the gateway status and reconcile the pending payment before recommending a retry.",
        }

    if captured_count >= 2 and runbook_id == "RUNBOOK-duplicate-capture":
        captured_ids = payment_facts["captured_payment_ids"]
        return {
            "status": "finding",
            "finding": f"The records show {captured_count} captured payments for the same order.",
            "evidence_ids": [*captured_ids, runbook_id],
            "action": "review_duplicate_reversal",
            "next_action": "Verify and reconcile the captures with the payment provider before requesting an approved reversal.",
        }

    overdue_scan_ids = [log["log_id"] for log in ticket["logs"] if log["event"] == "carrier_scan_overdue"]
    if overdue_scan_ids and runbook_id == "RUNBOOK-carrier-scan-stalled":
        return {
            "status": "finding",
            "finding": "The logs show an overdue carrier scan. That event alone does not confirm carrier handoff.",
            "evidence_ids": [*overdue_scan_ids, runbook_id],
            "action": "verify_carrier_handoff",
            "next_action": (
                "Verify the carrier handoff and latest scan, and open a carrier trace only if the delivery window has passed."
            ),
        }
    if ticket_diagnosis["category"] == "pending_authorization_hold":
        evidence_ids = list(ticket_diagnosis["evidence_ids"])
        if runbook_id == "RUNBOOK-authorization-hold":
            evidence_ids.append(runbook_id)
        return {
            "status": "finding",
            "finding": ticket_diagnosis["finding"],
            "evidence_ids": evidence_ids,
            "action": "check_authorization_hold",
            "next_action": (
                "Check the latest hold status with the payment provider. Explain the difference "
                "between the authorization hold and the captured payment, and recheck if both entries settle."
            ),
        }
    return None


def diagnose_ticket(ticket):
    payment_facts = captured_payment_facts(ticket["payments"])
    captured_ids = payment_facts["captured_payment_ids"]
    capture_count = payment_facts["captured_payment_count"]
    if capture_count >= 2:
        return {
            "category": "possible_duplicate_charge",
            "finding": f"The records show {capture_count} captured payments for the same order.",
            "evidence_ids": captured_ids,
            "next_action": "Verify the captures with the payment provider before deciding on a refund.",
        }

    authorized = [payment for payment in ticket["payments"] if payment["status"] == "authorized"]
    pending_release = [log for log in ticket["logs"] if log["event"] == "hold_release_pending"]

    if capture_count == 1 and authorized and pending_release:
        return {
            "category": "pending_authorization_hold",
            "finding": (
                "The records show one captured payment and an authorization hold "
                "whose release was pending at the time of the log."
            ),
            "evidence_ids": [
                captured_ids[0],
                *(payment["payment_id"] for payment in authorized),
                *(log["log_id"] for log in pending_release),
            ],
            "next_action": "Check the latest hold status with the payment provider.",
        }

    return {
        "category": "no_matching_rule",
        "finding": "The available payment and log evidence does not match either diagnosis rule.",
        "evidence_ids": [],
        "next_action": "Review the ticket and its related records manually.",
    }
