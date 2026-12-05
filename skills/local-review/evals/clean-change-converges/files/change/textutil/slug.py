import re

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def slugify(text: str, max_length: int | None = None) -> str:
    """Lowercase `text`, replace runs of non-alphanumerics with '-', trim dashes.

    If `max_length` is given, truncate to at most that many characters without
    leaving a trailing dash.
    """
    slug = _NON_ALNUM.sub("-", text.lower()).strip("-")
    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug
