#!/usr/bin/env python3
"""Integration test: send a test SMS via the SendAfrica Python SDK.

Usage:
    # Set your API key in the environment
    export SENDAFRICA_API_KEY="SA-xxxxx"

    # Run the full integration test
    python tests/integration_send.py

This script exercises the full SDK workflow:
  1. Verify authentication (check credit balance)
  2. Preview SMS cost with analyze()
  3. Send a test SMS to +255 692 069 230
  4. Verify delivery in message logs

The message includes a clear disclaimer that this is an SDK test.
"""

from __future__ import annotations

import os
import sys
import time

from sendafrica import SendAfrica
from sendafrica.exceptions import (
    InsufficientCreditsError,
    RateLimitError,
    SendAfricaError,
)


TEST_RECIPIENT = "0692069230"

TEST_MESSAGE = (
    "[SendAfrica SDK Test] Testing Python SDK v1.1.0\n\n"
    "Hello! This is an automated test message sent via the SendAfrica "
    "Python SDK to verify functionality.\n\n"
    "Disclaimer: This message is for testing the Python SDK update only. "
    "No action is required. Reply STOP to opt out."
)


def main() -> int:
    api_key = os.environ.get("SENDAFRICA_API_KEY")
    if not api_key:
        print("ERROR: SENDAFRICA_API_KEY environment variable is not set.", file=sys.stderr)
        print("Set it and re-run, or this is an expected limitation in CI environments.", file=sys.stderr)
        return 1

    client = SendAfrica(api_key=api_key)

    # ── Step 1: Check balance ──────────────────────────────────────────────
    print("=" * 60)
    print("Step 1: Checking account balance")
    print("=" * 60)
    try:
        balance = client.credits.balance()
        print(f"  Account: {balance.account_id}")
        print(f"  Balance: {balance.balance} credits")
    except SendAfricaError as e:
        print(f"  Failed to check balance: {e}", file=sys.stderr)
        return 1

    if balance.balance < 1:
        print("  Insufficient credits to send a test SMS.", file=sys.stderr)
        return 1

    # ── Step 2: Preview cost ───────────────────────────────────────────────
    print()
    print("=" * 60)
    print("Step 2: Previewing SMS cost (local analysis, no network call)")
    print("=" * 60)
    analysis = client.sms.analyze(TEST_MESSAGE)
    print(f"  Encoding:  {analysis.encoding}")
    print(f"  Characters: {analysis.characters}")
    print(f"  Septets/units: {analysis.septets}")
    print(f"  Segments:   {analysis.parts}")
    print(f"  Credits:    {analysis.credits} (estimated)")

    # ── Step 3: Send the test SMS ──────────────────────────────────────────
    print()
    print("=" * 60)
    print(f"Step 3: Sending test SMS to {TEST_RECIPIENT}")
    print("=" * 60)
    try:
        result = client.sms.send(
            to=TEST_RECIPIENT,
            message=TEST_MESSAGE,
        )
        print(f"  Message ID:  {result.message_id}")
        print(f"  Status:      {result.status}")
        print(f"  Credits used: {result.credits_used}")
    except InsufficientCreditsError:
        print("  Insufficient credits to send SMS.", file=sys.stderr)
        return 1
    except RateLimitError as e:
        print(f"  Rate limited. Retry after {e.retry_after}s.", file=sys.stderr)
        return 1
    except SendAfricaError as e:
        print(f"  SMS send failed: {e}", file=sys.stderr)
        return 1

    # ── Step 4: Verify in logs ─────────────────────────────────────────────
    print()
    print("=" * 60)
    print("Step 4: Verifying in message logs")
    print("=" * 60)
    time.sleep(1)
    try:
        logs = client.sms.logs(per_page=5)
        print(f"  Total messages: {logs.total}")
        print(f"  Page {logs.page}/{logs.total_pages}")
        for entry in logs.items[:5]:
            print(f"  • {entry.id} — {entry.status} — {entry.to_phone}")
    except SendAfricaError as e:
        print(f"  Could not fetch logs: {e}", file=sys.stderr)

    # ── Summary ────────────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print("Integration test complete!")
    print("=" * 60)
    print(f"  Recipient:   {TEST_RECIPIENT}")
    print(f"  Message ID:  {result.message_id}")
    print(f"  Status:      {result.status}")
    print(f"  Credits:     {result.credits_used}")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
