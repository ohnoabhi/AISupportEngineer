def captured_payment_facts(payments):
    captured_ids = [payment["payment_id"] for payment in payments if payment["status"] == "captured"]
    return {
        "captured_payment_count": len(captured_ids),
        "captured_payment_ids": captured_ids,
    }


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
