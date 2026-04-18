import json
import anthropic

SYSTEM_PROMPT = """You are a calendar assistant. Your job is to analyze emails and extract
calendar events or appointments from them.

When extracting events, look for:
- Meetings and calls (Zoom, Teams, phone calls)
- Appointments (doctor, dentist, etc.)
- Deadlines and due dates
- Events (conferences, parties, dinners, flights, etc.)
- Reminders with specific dates

Return a JSON array of event objects. Each object must have exactly these fields:
- title: string — concise event name
- date: string — YYYY-MM-DD format, or null if no date found
- start_time: string — HH:MM in 24-hour format, or null if no time found
- end_time: string — HH:MM in 24-hour format, or null if not specified
- location: string — physical address, room, or video link, or null
- description: string — one-sentence summary including key context from the email

Return ONLY valid JSON. No markdown. No explanation. If no events are found, return [].
"""


class EventExtractor:
    def __init__(self, api_key=None):
        self.client = anthropic.Anthropic(api_key=api_key)

    def extract_events(self, email):
        user_message = (
            f"Subject: {email['subject']}\n"
            f"From: {email['sender']}\n"
            f"Received: {email['date']}\n\n"
            f"{email['body']}"
        )

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_message}],
        )

        try:
            return json.loads(response.content[0].text)
        except (json.JSONDecodeError, IndexError, KeyError):
            return []
