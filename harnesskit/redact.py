"""Best-effort secret redaction for harness logs and prompts.

This is a pragmatic safety net, not a proof that a log is free of sensitive
information.  It is intentionally dependency-free and deterministic.
"""
from __future__ import annotations

import re
from typing import Any


_MARKER = "[REDACTED:{kind}]"

_PRIVATE_KEY = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----.*?-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    re.DOTALL,
)
_URL_CREDENTIALS = re.compile(
    r"(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)(?P<user>[^/\s:@]+):(?P<password>[^/\s@]+)@"
)
_AUTH_HEADER = re.compile(
    r"(?i)(?P<prefix>\b(?:proxy-)?authorization\s*[:=]\s*[\"']?(?:bearer|basic|token)\s+)"
    r"(?P<token>[^\s\"']+)"
)
_BEARER = re.compile(r"(?i)\b(?P<prefix>bearer\s+)(?P<token>[A-Za-z0-9._~+/=-]{12,})")

_KNOWN_TOKENS = [
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GITHUB_PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("API_KEY", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}\b")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.([A-Za-z0-9_-]{8,})\.([A-Za-z0-9_-]{8,})\b")),
]

# key=value, key: value, "key": "value".  We deliberately avoid matching keys
# such as `tokenizer` or `passwordless` by requiring a word boundary and a separator.
_ASSIGNMENT = re.compile(
    r"""(?imx)
    (?P<prefix>
        (?P<quote>["']?)
        (?P<key>\b(?:api[_-]?key|apikey|secret(?:[_-]?key)?|client[_-]?secret|
                   access[_-]?token|refresh[_-]?token|auth[_-]?token|password|passwd|pwd|token|
                   private[_-]?key)\b)
        (?P=quote)\s*[:=]\s*
    )
    (?P<value>"[^"\n]{4,}"|'[^'\n]{4,}'|[^\s,;]{4,})
    """
)
_PLACEHOLDERS = {
    "", "string", "number", "boolean", "true", "false", "null", "undefined",
    "none", "any", "unknown", "required", "redacted", "changeme",
}


def _redact_known(text: str) -> tuple[str, int]:
    count = 0

    def repl(match):
        nonlocal count
        count += 1
        return _MARKER.format(kind="PRIVATE_KEY")

    text = _PRIVATE_KEY.sub(repl, text)

    def url_repl(match):
        nonlocal count
        if "REDACTED" in match.group("password"):
            return match.group(0)
        count += 1
        return match.group("scheme") + match.group("user") + ":[REDACTED:URL_PASSWORD]@"

    text = _URL_CREDENTIALS.sub(url_repl, text)

    def auth_repl(match):
        nonlocal count
        if "REDACTED" in match.group("token"):
            return match.group(0)
        count += 1
        return match.group("prefix") + "[REDACTED:AUTH]"

    text = _AUTH_HEADER.sub(auth_repl, text)
    text = _BEARER.sub(auth_repl, text)

    for kind, pattern in _KNOWN_TOKENS:
        def token_repl(match, token_kind=kind):
            nonlocal count
            count += 1
            return _MARKER.format(kind=token_kind)
        text = pattern.sub(token_repl, text)
    return text, count


def _assignment_repl(match: re.Match) -> str:
    value = match.group("value")
    raw = value.strip()
    if "REDACTED" in raw:
        return match.group(0)
    unquoted = raw[1:-1] if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'" else raw
    if unquoted.lower() in _PLACEHOLDERS:
        return match.group(0)
    if unquoted.startswith(("$", "<", "{", "[")):
        return match.group(0)
    key = match.group("key").lower()
    kind = "API_KEY" if "key" in key else "SECRET"
    return match.group("prefix") + _MARKER.format(kind=kind)


def redact_text(text: str) -> tuple[str, int]:
    """Return ``(redacted_text, replacement_count)``.

    Already-redacted markers are left untouched, so repeated calls are stable.
    """
    if not text:
        return text, 0
    cleaned, count = _redact_known(text)
    cleaned, assignments = _ASSIGNMENT.subn(_assignment_repl, cleaned)
    # Count assignments only when the replacement actually changed a value.
    if assignments:
        count += len(re.findall(r"\[REDACTED:(?:API_KEY|SECRET)\]", cleaned)) - len(
            re.findall(r"\[REDACTED:(?:API_KEY|SECRET)\]", text)
        )
    return cleaned, count


def redact_value(value: Any) -> tuple[Any, int]:
    """Recursively redact string values in JSON-like data."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        result = []
        count = 0
        for item in value:
            cleaned, extra = redact_value(item)
            result.append(cleaned)
            count += extra
        return result, count
    if isinstance(value, dict):
        result = {}
        count = 0
        for key, item in value.items():
            # Do not redact key names themselves (e.g. `password` schema fields);
            # only the values can carry secrets.
            cleaned, extra = redact_value(item)
            result[key] = cleaned
            count += extra
        return result, count
    return value, 0


def redact_file(root, relative: str) -> int:
    """Redact one file in place.  Returns the number of replacements."""
    from .storage import atomic, safe

    path = safe(root, relative)
    if not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8", errors="replace")
    cleaned, count = redact_text(text)
    if count:
        atomic(root, relative, cleaned.encode("utf-8"))
    return count


def scan_text_for_secrets(text: str) -> int:
    """Count would-be redactions without modifying the caller's text."""
    _, count = redact_text(text)
    return count
