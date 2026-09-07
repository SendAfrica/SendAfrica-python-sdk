"""sendafrica CLI — thin wrapper around the SDK.

Usage:
    sendafrica balance
    sendafrica sms send --to 0712345678 --message "Hello"
    sendafrica sms logs --status delivered
    sendafrica rates
    sendafrica sender-ids list
    sendafrica sender-ids requirements
"""

from __future__ import annotations

import argparse
import sys

from .client import SendAfrica
from .exceptions import SendAfricaError


def main() -> None:
    parser = argparse.ArgumentParser(prog="sendafrica")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("balance", help="Show current SMS credit balance")

    sms_parser = sub.add_parser("sms", help="SMS operations")
    sms_sub = sms_parser.add_subparsers(dest="sms_command", required=True)
    send_parser = sms_sub.add_parser("send", help="Send a single SMS")
    send_parser.add_argument("--to", required=True)
    send_parser.add_argument("--message", required=True)
    send_parser.add_argument("--sender", default=None)

    logs_parser = sms_sub.add_parser("logs", help="List SMS message logs")
    logs_parser.add_argument("--page", type=int, default=1)
    logs_parser.add_argument("--per-page", type=int, default=25)
    logs_parser.add_argument("--status", default=None,
                             choices=["pending", "sent", "delivered", "failed"])

    sub.add_parser("rates", help="Show the international rate card")

    sid_parser = sub.add_parser("sender-ids", help="Sender ID management")
    sid_sub = sid_parser.add_subparsers(dest="sid_command", required=True)
    sid_sub.add_parser("list", help="List registered sender IDs")
    sid_sub.add_parser("requirements", help="Show registration requirements")
    sid_sub.add_parser("usable", help="List usable sender IDs")

    args = parser.parse_args()

    try:
        client = SendAfrica()  # reads SENDAFRICA_API_KEY from env
    except SendAfricaError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    try:
        if args.command == "balance":
            balance = client.credits.balance()
            print(f"Credits: {balance.balance}")
        elif args.command == "sms" and args.sms_command == "send":
            result = client.sms.send(to=args.to, message=args.message, sender=args.sender)
            print(f"Sent: {result.message_id} (status={result.status}, credits={result.credits_used})")
        elif args.command == "sms" and args.sms_command == "logs":
            logs = client.sms.logs(
                page=args.page,
                per_page=args.per_page,
                status=args.status,
            )
            print(f"Total: {logs.total} | Page {logs.page}/{logs.total_pages}")
            for entry in logs.items:
                status_icon = "✓" if entry.status == "delivered" else "•"
                print(f"  {status_icon} {entry.to_phone} — {entry.status} ({entry.credits_used} credits)")
        elif args.command == "rates":
            rates = client.rates.list()
            print(f"{'Country':<20} {'ISO2':<5} {'Dial':<8} {'TZS':>8}")
            print("-" * 45)
            for r in rates:
                print(f"{r.name:<20} {r.iso2:<5} {r.dial_code:<8} {r.rate_tzs:>8.0f}")
        elif args.command == "sender-ids" and args.sid_command == "list":
            sids = client.sender_ids.list()
            for sid in sids:
                print(f"  {sid.name:<15} {sid.status:<10} usable={sid.is_usable}")
        elif args.command == "sender-ids" and args.sid_command == "requirements":
            reqs = client.sender_ids.requirements()
            if reqs.eligibility:
                e = reqs.eligibility
                print(f"Can request: {e.can_request}")
                if e.required_units:
                    print(f"  Required units: {e.required_units}, purchased: {e.purchased_units}")
            if reqs.sender_id_rules:
                rules = reqs.sender_id_rules
                print(f"Name rules: {rules.pattern}")
                if rules.reserved_names:
                    print(f"Reserved: {', '.join(rules.reserved_names[:10])}...")
            if reqs.purposes:
                print(f"Purposes: {', '.join(reqs.purposes)}")
        elif args.command == "sender-ids" and args.sid_command == "usable":
            usable = client.sender_ids.usable()
            for sid in usable:
                marker = " (default)" if sid.is_default else ""
                print(f"  {sid.name:<15} {sid.type:<16} {marker}")
    except SendAfricaError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
