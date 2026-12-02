import re


class MemoryExtractor:

    EXPLICIT_PATTERN = re.compile(
        r"^(?:please\s+)?remember(?:\s+that)?\s+(.+)$",
        re.IGNORECASE | re.DOTALL,
    )

    PREFERENCE_PATTERN = re.compile(
        r"^(?:i prefer|my favorite|my preferred|"
        r"i usually use|i always use)\b",
        re.IGNORECASE,
    )

    SENSITIVE_PATTERN = re.compile(
        r"\b(password|passcode|secret|api key|"
        r"private key|otp|credit card|"
        r"bank account|recovery phrase)\b",
        re.IGNORECASE,
    )

    def extract(self, message, memory_type="profile"):
        text = message.strip()

        if not text or len(text) > 800:
            return []

        explicit = self.EXPLICIT_PATTERN.fullmatch(text)

        if explicit:
            text = explicit.group(1).strip()
        elif not self.PREFERENCE_PATTERN.match(text):
            return []

        if not text or self.SENSITIVE_PATTERN.search(text):
            return []

        if text.endswith("?"):
            return []

        category = (
            "preference"
            if self.PREFERENCE_PATTERN.match(text)
            else "general"
        )

        return [{
            "text": text,
            "category": category,
            "importance": 70,
            "confidence": 0.8,
            "source": "conversation",
            "profile": True,
            "sensitive": False,
        }]
