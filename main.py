#!/usr/bin/env python3
"""
MysticRiver — Gmail → Apple Calendar sync

Usage:
  python main.py                        # sync last 20 emails, auto-detect mode
  python main.py --max-emails 50        # process more emails
  python main.py --query "is:unread"    # filter with a Gmail search query
  python main.py --export-ics           # always write .ics file (skip CalDAV)
  python main.py --output events.ics    # custom output filename
"""

import os
import sys
import argparse

from dotenv import load_dotenv

from src.gmail_client import GmailClient
from src.event_extractor import EventExtractor
from src.calendar_client import AppleCalendarClient

load_dotenv()


def parse_args():
    p = argparse.ArgumentParser(description='Sync Gmail events to Apple Calendar')
    p.add_argument('--max-emails', type=int, default=20, metavar='N',
                   help='Number of emails to process (default: 20)')
    p.add_argument('--query', type=str, default='',
                   help='Gmail search query e.g. "is:unread" or "from:boss@work.com"')
    p.add_argument('--export-ics', action='store_true',
                   help='Export events to an .ics file instead of pushing via CalDAV')
    p.add_argument('--output', type=str, default='gmail_events.ics',
                   help='Output filename when using --export-ics (default: gmail_events.ics)')
    return p.parse_args()


def main():
    args = parse_args()

    anthropic_key = os.getenv('ANTHROPIC_API_KEY')
    apple_id = os.getenv('APPLE_ID')
    apple_password = os.getenv('APPLE_APP_PASSWORD')

    if not anthropic_key:
        sys.exit("Error: ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in.")

    # Determine sync mode
    use_ics = args.export_ics or not (apple_id and apple_password)
    if use_ics and not args.export_ics:
        print("Note: APPLE_ID or APPLE_APP_PASSWORD not set — will export .ics file instead.")

    print("Authenticating with Gmail...")
    gmail = GmailClient()

    print(f"Fetching up to {args.max_emails} email(s)" +
          (f' matching "{args.query}"' if args.query else '') + "...")
    emails = gmail.get_emails(max_results=args.max_emails, query=args.query)
    print(f"Retrieved {len(emails)} email(s).\n")

    extractor = EventExtractor(api_key=anthropic_key)
    calendar = AppleCalendarClient(
        username=apple_id,
        password=apple_password,
        use_ics_export=use_ics,
    )

    all_events = []

    for i, email in enumerate(emails, 1):
        subject_preview = email['subject'][:60]
        print(f"[{i}/{len(emails)}] {subject_preview}")
        events = extractor.extract_events(email)

        if not events:
            print("       No events found.")
            continue

        for ev in events:
            print(f"       + {ev.get('title')} — {ev.get('date') or 'no date'}")
            if not use_ics:
                try:
                    calendar.push_event(ev)
                    print("         Pushed to Apple Calendar.")
                except Exception as exc:
                    print(f"         Failed to push: {exc}")

        all_events.extend(events)

    print(f"\nTotal events found: {len(all_events)}")

    if use_ics and all_events:
        path = calendar.export_ics(all_events, output_path=args.output)
        print(f"Exported to: {path}")
        print("To import: open Calendar.app → File → Import → select the file.")
    elif not use_ics:
        print("All events pushed directly to your iCloud calendar.")
    else:
        print("No events to export.")


if __name__ == '__main__':
    main()
