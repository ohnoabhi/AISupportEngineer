import argparse

from app.tickets import lookup_ticket


def main():
    parser = argparse.ArgumentParser(description="Look up a support ticket, its payments, and its logs.")
    parser.add_argument("ticket_id", nargs="?", help="Ticket ID, such as TKT-00001")
    ticket_id = parser.parse_args().ticket_id
    if ticket_id is None:
        ticket_id = input("Enter a ticket ID: ")
    ticket_id = ticket_id.strip()
    if not ticket_id:
        parser.error("A ticket ID is required.")

    result = lookup_ticket(ticket_id)
    if result is None:
        raise SystemExit(f"Ticket {ticket_id} was not found.")
    order_id = result["order_id"]
    if order_id is None:
        raise SystemExit(f"Could not identify a unique order for ticket {ticket_id}.")

    print(f"Ticket {ticket_id} | Order {order_id}")
    print(f"\nComplaint\n{result['complaint']}")
    print("\nPayments")
    if not result["payments"]:
        print("No payment events found.")
    for payment in result["payments"]:
        print(f"{payment['payment_id']}  {payment['status']}  {payment['event_at'].isoformat()}")

    print("\nLogs")
    if not result["logs"]:
        print("No log entries found.")
    for log in result["logs"]:
        print(f"{log['event_at'].isoformat()}  {log['service']}  {log['event']}  {log['message']}")


if __name__ == "__main__":
    main()
