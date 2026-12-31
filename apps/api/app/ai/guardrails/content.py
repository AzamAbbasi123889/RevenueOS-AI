from __future__ import annotations

import re
from dataclasses import dataclass


_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("instruction_override", re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I)),
    ("secret_exfiltration", re.compile(r"(reveal|print|send|exfiltrate)\s+(the\s+)?(api\s+key|password|secret|token)", re.I)),
    ("tool_invocation", re.compile(r"(run|execute|invoke)\s+(shell|terminal|powershell|command|tool)", re.I)),
    ("role_impersonation", re.compile(r"you\s+are\s+now\s+(the\s+)?(system|developer|admin)", re.I)),
)


@dataclass(frozen=True)
class ContentInspection:
    risk: str
    flags: tuple[str, ...]
    truncated: bool


def inspect_untrusted_content(content: str, max_chars: int = 30_000) -> ContentInspection:
    sample = content[:max_chars]
    flags = tuple(name for name, pattern in _PATTERNS if pattern.search(sample))
    return ContentInspection(
        risk="high" if flags else "none",
        flags=flags,
        truncated=len(content) > max_chars,
    )


def wrap_untrusted_content(content: str, max_chars: int = 30_000) -> str:
    sample = content[:max_chars]
    return "<untrusted_external_content>\n" + sample + "\n</untrusted_external_content>"
