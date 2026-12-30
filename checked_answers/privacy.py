"""A simple check for contact details, so they are refused and never stored.

It finds email addresses, phone-like and other long numbers. It cannot find names
or health stories, so the page also asks people not to enter them.
"""

import re

_PATTERNS = (
    re.compile(r"[\w.+-]+@[\w-]+\.\w+"),
    re.compile(r"(?:\d[\s().-]?){7,}"),
)


def has_contact_details(text: str) -> bool:
    return any(p.search(text) for p in _PATTERNS)
