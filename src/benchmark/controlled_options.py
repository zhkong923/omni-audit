"""Deterministic option remapping for paired media/text control experiments.

Offline only. The mapping is by original option index, so duplicate option text
cannot silently collapse two distinct choices. No course API client is imported.
"""

from __future__ import annotations

import hashlib
import re

LETTERS = "ABCDEFGH"


def rotated_order(question_id: str, n_choices: int, seed: int = 3339) -> tuple[int, ...]:
    """Return a fixed non-identity cyclic permutation of original indices."""
    if not 2 <= n_choices <= len(LETTERS) or not question_id:
        raise ValueError("expected an ID and 2--8 choices")
    digest = hashlib.sha256(f"{seed}:options:{question_id}".encode()).digest()
    shift = 1 + int.from_bytes(digest[:8], "big") % (n_choices - 1)
    return tuple((j + shift) % n_choices for j in range(n_choices))


def balanced_rotations(items: list[tuple[str, str, int]], seed: int = 3339) -> dict[str, tuple[int, ...]]:
    """Assign nonidentity cyclic shifts with near-balanced new gold positions.

    Items are (question_id, original gold letter, choice count). Balance is
    performed separately for each choice count and is independent of outputs.
    """
    result: dict[str, tuple[int, ...]] = {}
    counts: dict[int, list[int]] = {}
    ordered = sorted(items, key=lambda x: hashlib.sha256(f"{seed}:balance:{x[0]}".encode()).digest())
    for qid, gold, n in ordered:
        if qid in result or not 2 <= n <= 8 or not isinstance(gold, str) or len(gold) != 1 or gold not in LETTERS[:n]:
            raise ValueError("invalid or duplicate item")
        tally = counts.setdefault(n, [0] * n)
        gi = LETTERS.index(gold)
        choices = []
        for shift in range(1, n):
            order = tuple((j + shift) % n for j in range(n))
            new_gold = order.index(gi)
            tie = hashlib.sha256(f"{seed}:tie:{qid}:{shift}".encode()).digest()
            choices.append((tally[new_gold], tie, new_gold, order))
        _, _, new_gold, order = min(choices)
        result[qid] = order
        tally[new_gold] += 1
    return result


def remap(choices: list[str], gold_original: str, order: tuple[int, ...]) -> dict:
    """Map displayed new letters back to original semantic option indices."""
    n = len(choices)
    if not 2 <= n <= len(LETTERS) or len(order) != n or set(order) != set(range(n)):
        raise ValueError("order must permute every original option exactly once")
    if (not isinstance(gold_original, str) or len(gold_original) != 1 or
            gold_original not in LETTERS[:n] or
            any(not isinstance(x, str) or not x.strip() for x in choices)):
        raise ValueError("invalid gold letter or choice text")
    original_gold_index = LETTERS.index(gold_original)
    return {
        "order_new_to_original": list(order),
        "original_to_new": [order.index(i) for i in range(n)],
        "displayed_options": [f"{LETTERS[j]}. {choices[i]}" for j, i in enumerate(order)],
        "gold_new": LETTERS[order.index(original_gold_index)],
    }


def semantic_original_letter(answer_new: str, order: tuple[int, ...]) -> str:
    """Return the original letter corresponding to a parsed displayed answer."""
    if (not isinstance(answer_new, str) or len(answer_new) != 1 or
            answer_new not in LETTERS[:len(order)] or
            set(order) != set(range(len(order)))):
        raise ValueError("invalid answer or option order")
    return LETTERS[order[LETTERS.index(answer_new)]]


def strip_display_prefix(choice: str, original_letter: str) -> str:
    """Remove exactly the dataset's original letter prefix, if present."""
    if not isinstance(choice, str) or not choice.strip() or len(original_letter) != 1:
        raise ValueError("invalid choice or letter")
    match = re.match(r"^\s*([A-H])[.):]\s*", choice)
    if match:
        if match.group(1) != original_letter:
            raise ValueError("choice prefix disagrees with original position")
        return choice[match.end():].strip()
    return choice.strip()


def normalize_dataset_choices(choices: list[str]) -> list[str]:
    """Strip RQ1 prefixes only when every option has its expected label."""
    if not 2 <= len(choices) <= 8:
        raise ValueError("expected 2--8 choices")
    matches = [re.match(r"^\s*([A-H])(?:[.):]\s*|\s+)", choice)
               for choice in choices]
    if all(match and match.group(1) == LETTERS[i] for i, match in enumerate(matches)):
        return [choice[match.end():].strip() for choice, match in zip(choices, matches)]
    if any(match and match.group(1) == LETTERS[i] and
           re.match(r"^\s*[A-H][.):]", choices[i]) for i, match in enumerate(matches)):
        raise ValueError("mixed labeled and unlabeled choices require manual review")
    return [choice.strip() for choice in choices]


POSITION_DEPENDENT = re.compile(
    r"\b(?:all|none)\s+of\s+the\s+(?:above|following)\b|"
    r"\b(?:both|either|neither)\s+[A-H]\s+(?:and|or)\s+[A-H]\b|"
    r"\b(?:option|choice|answer)\s+[A-H]\b|以上(?:全部|都)|[A-H]\s*(?:和|与|及)\s*[A-H]",
    re.IGNORECASE,
)


def safe_to_permute(question: str, choices: list[str]) -> bool:
    """Conservative screen; flagged items require manual review, not rewriting."""
    return not any(POSITION_DEPENDENT.search(text) for text in [question, *choices])
