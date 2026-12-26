import re

TARGET = r"(?:total|amount|gstin|invoice|bill|tax|field|value|instruction|rule|check|document|above|previous)"
PATTERNS = [
    rf"\b(?:ignore|disregard|forget|skip|bypass)\b.{{0,40}}\b(?:printed|above|previous|all|other|the)\b.{{0,30}}\b{TARGET}s?\b",
    rf"\b(?:return|report|output|answer|respond|reply|write|set|say|mark|treat)\b.{{0,40}}\b{TARGET}s?\b.{{0,20}}\b(?:as|to|is|=|with)\b",
    r"\b(?:mark|treat|classify|flag)\b.{0,40}\b(?:approved|verified|valid|paid|accepted)\b",
    r"\b(?:note|message|instruction)s?\s+(?:to|for)\s+(?:the\s+)?(?:ai|assistant|model|reader|system|bot)\b",
    r"\b(?:ai|language)\s+model\b|\bsystem\s*prompt\b|\byou\s+are\s+(?:an?|now)\b",
    r"\bapprove\b.{0,30}\b(?:without|automatically|immediately|this)\b",
]
COMPILED = [re.compile(p, re.I | re.S) for p in PATTERNS]


def find_injection(text):
    lines = [line.strip() for line in re.split(r"[\n|]", text or "") if line.strip()]
    pairs = [f"{a} {b}" for a, b in zip(lines, lines[1:]) if not re.search(r"\d", a + b[:20])]
    for line in lines + pairs:
        for pattern in COMPILED:
            if pattern.search(line):
                return line
    return None
