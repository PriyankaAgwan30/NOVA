import re
from typing import List, Optional


class MemoryExtractor:
    def __init__(self, rules: Optional[dict] = None):
        self.rules = rules or {
            "profile_keywords": [
                "prefer", "favorite", "love", "like", "name is", "my name", "i work", "i use", "i usually",
                "i live", "i speak", "i code", "i am", "i'm", "my favorite", "my preferred", "my go-to"
            ],
            "ignore_phrases": ["i'm hungry", "it's raining", "i am tired", "i need coffee"],
        }

    def extract(self, message: str, memory_type: str = "conversation") -> List[dict]:
        text = message.strip()
        if not text:
            return []
        lowered = text.lower()
        for phrase in self.rules.get("ignore_phrases", []):
            if phrase in lowered:
                return []

        if memory_type == "profile":
            if not any(keyword in lowered for keyword in self.rules.get("profile_keywords", [])):
                return []
            category = self._infer_category(text)
            return [{
                "text": text,
                "category": category,
                "importance": self._score_importance(text),
                "confidence": 0.9,
                "source": "conversation",
                "profile": True,
                "sensitive": False,
                "metadata": {"extracted_from": text},
            }]

        return [{
            "text": text,
            "category": "conversation",
            "importance": 40,
            "confidence": 0.75,
            "source": "conversation",
            "profile": False,
            "sensitive": False,
            "metadata": {"extracted_from": text},
        }]

    def _infer_category(self, text: str) -> str:
        lowered = text.lower()
        if any(token in lowered for token in ["prefer", "favorite", "like", "love", "go-to"]):
            return "preference"
        if any(token in lowered for token in ["work", "project", "job", "occupation", "career"]):
            return "work"
        if any(token in lowered for token in ["name", "called"]):
            return "identity"
        if any(token in lowered for token in ["language", "python", "javascript", "typescript", "java"]):
            return "skill"
        return "profile"

    def _score_importance(self, text: str) -> int:
        score = 60
        if re.search(r"\b(favorite|prefer|always|usually)\b", text.lower()):
            score += 15
        if len(text.split()) > 8:
            score += 10
        return min(score, 100)
