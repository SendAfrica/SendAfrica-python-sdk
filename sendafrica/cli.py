"""sendafrica CLI — thin wrapper around the SDK.

Usage:
    sendafrica balance
    sendafrica sms send --to 0712345678 --message "Hello"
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
    except SendAfricaError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
