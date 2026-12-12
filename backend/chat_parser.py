import re


def parse_chat_text(text):
    messages = []

    pattern = re.compile(r"^\[(.*?)\]\s(.*?):\s(.*)$")

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        match = pattern.match(line)

        if match:
            timestamp, sender, message = match.groups()

            messages.append(
                {"timestamp": timestamp, "sender": sender, "message": message}
            )

        elif messages:
            messages[-1]["message"] += "\n" + line

    return messages
