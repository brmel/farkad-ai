from __future__ import annotations

import unicodedata


def words(said: str) -> list[str]:
    kept = (
        " " if unicodedata.category(c)[0] in "PSZ" else c
        for c in unicodedata.normalize("NFKC", said).casefold()
        if unicodedata.category(c) != "Mn"
    )
    return "".join(kept).split()
