def diagnose_ticket(ticket):
    captured = [payment for payment in ticket["payments"] if payment["status"] == "captured"]
    if len(captured) >= 2:
        return {
            "category": "possible_duplicate_charge",
            "finding": f"The records show {len(captured)} captured payments for the same order.",
            "evidence_ids": [payment["payment_id"] for payment in captured],
            "next_action": "Verify the captures with the payment provider before deciding on a refund.",
        }

    authorized = [payment for payment in ticket["payments"] if payment["status"] == "authorized"]
    pending_release = [log for log in ticket["logs"] if log["event"] == "hold_release_pending"]

    if len(captured) == 1 and authorized and pending_release:
        return {
            "category": "pending_authorization_hold",
            "finding": (
                "The records show one captured payment and an authorization hold "
                "whose release was pending at the time of the log."
            ),
            "evidence_ids": [
                captured[0]["payment_id"],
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
