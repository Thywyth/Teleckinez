"""Text normalization shared by configuration and NLU."""

import re
import unicodedata

# Typographic and modifier apostrophes that STT, keyboards and YAML files produce.
_APOSTROPHES = str.maketrans({"’": "'", "ʼ": "'", "`": "'", "‘": "'", "´": "'"})
_SPACES = re.compile(r"\s+")


def normalize_name(text: str) -> str:
    """Lowercase, unify apostrophes and whitespace: "П’ять  Хвилин" -> "п'ять хвилин"."""
    text = unicodedata.normalize("NFC", text).translate(_APOSTROPHES).lower()
    return _SPACES.sub(" ", text).strip()


_FEMININE_ACC = {"а": "у", "я": "ю", "А": "У", "Я": "Ю"}


def accusative_uk(title: str) -> str:
    """Accusative of a Ukrainian title for impersonal phrases ("Кавоварку увімкнено").

    Leading words ending in -а/-я (feminine adjectives and the head noun) change
    to -у/-ю; the rest ("на кухні", "в гаражі") stays. Masculine, neuter and
    plural inanimate titles keep their form. Titles the rule gets wrong set
    `title_acc` in devices.yaml.
    """
    words = title.split(" ")
    for i, word in enumerate(words):
        if len(word) < 3 or word[-1] not in _FEMININE_ACC:  # "на", "у": prepositions
            break
        if word[-1] in "яЯ" and (word[-2] == word[-3] or word[-2] in "'’ʼ"):
            break  # neuter: "опалення", "подвір'я"
        words[i] = word[:-1] + _FEMININE_ACC[word[-1]]
    return " ".join(words)
