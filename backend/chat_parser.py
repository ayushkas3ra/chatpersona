import re


DATE = r"\d{1,2}[./-]\d{1,2}[./-]\d{2,4}"
TIME = r"\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?"
TIMESTAMP = rf"{DATE},?\s+{TIME}"

HEADER_PATTERN = re.compile(
    rf"^(?:\[(?P<bracketed>{TIMESTAMP})\]\s*"
    rf"|(?P<unbracketed>{TIMESTAMP})\s+-\s+)"
    rf"(?P<body>.*)$",
    re.IGNORECASE,
)

MESSAGE_PATTERN = re.compile(
    r"^(?P<sender>[^:]+):\s*(?P<message>.*)$"
)

MEDIA_PLACEHOLDERS = {
    "<media omitted>",
    "image omitted",
    "video omitted",
    "audio omitted",
    "sticker omitted",
    "document omitted",
}


def parse_chat_text(text):
    messages = []
    current_message = None

    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip(
            "\ufeff\u200e\u200f"
        ).strip()

        if not line:
            continue

        header = HEADER_PATTERN.match(line)

        if header:
            current_message = None

            timestamp = (
                header.group("bracketed")
                or header.group("unbracketed")
            )

            body = header.group("body")
            match = MESSAGE_PATTERN.match(body)

            if not match:
                continue

            sender = match.group("sender").strip()
            message = match.group("message").strip()

            if not sender:
                continue

            if message.casefold() in MEDIA_PLACEHOLDERS:
                continue

            current_message = {
                "timestamp": timestamp,
                "sender": sender,
                "message": message,
            }

            messages.append(current_message)

        elif current_message is not None:
            if current_message["message"]:
                current_message["message"] += "\n" + line
            else:
                current_message["message"] = line

    return [
        message
        for message in messages
        if message["message"].strip()
    ]