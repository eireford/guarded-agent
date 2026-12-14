"""Text from outside (emails, forms, web pages) goes back to the model inside tags that say so.

The tags are a signal, not a security boundary: the boundary is that no tool can do anything dangerous. But they help
the model keep "what the sender wants" apart from "what I was told to do", and a sender can't close the tag early.
"""

import re


def fence(kind: str, text: str) -> str:
    """`text` inside <untrusted_KIND> tags, with any such tag inside it defused."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", kind):
        raise ValueError(f"kind must be lower_snake_case, not {kind!r}")
    tag = f"untrusted_{kind}"
    cleaned = re.sub(rf"</?\s*{tag}\s*>", "[tag removed]", text, flags=re.IGNORECASE)
    return f"<{tag}>\n{cleaned}\n</{tag}>"
