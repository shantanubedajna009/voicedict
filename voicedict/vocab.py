"""A small, bounded, local vocabulary of words the user says often — proper nouns,
game/service/tool names, jargon — used to bias transcription and cleanup toward the
right spelling (e.g. "Tekken", "Bedrock", "Kubernetes"). Not a transcript log: only
individual notable *words* are kept, capped at MAX_TERMS, nothing sent anywhere except
as a short hint string. Stored as plain text so it's easy to read or hand-edit.
"""
import re
from .config import ROOT

VOCAB_PATH = ROOT / "vocab.txt"
MAX_TERMS = 150            # bounds file size / "how much context" this carries
MIN_COUNT_TO_SURFACE = 2   # a word must recur before it's trusted (avoids one-off noise)
HINT_TERMS = 30            # how many words go into the STT/cleanup hint
PINNED = 1_000_000         # sentinel count for manually-added (bare) lines — always surfaces

_STOPWORDS = {
    "i", "im", "ive", "ill", "the", "this", "that", "these", "those", "a", "an", "and",
    "or", "but", "so", "to", "of", "in", "on", "at", "for", "with", "is", "it", "its",
    "you", "your", "youre", "my", "me", "we", "us", "he", "she", "they", "them", "ok",
    "okay", "yes", "no", "please", "thanks", "hello", "hi", "um", "uh", "like", "well",
}
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]*")


def _load() -> dict:
    terms = {}
    if VOCAB_PATH.exists():
        for line in VOCAB_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if "\t" in line:
                term, _, count = line.partition("\t")
                terms[term] = int(count) if count.isdigit() else 1
            else:
                terms[line] = PINNED   # a bare line = you added it yourself -> always kept
    return terms


def _save(terms: dict):
    ranked = sorted(terms.items(), key=lambda kv: -kv[1])[:MAX_TERMS]
    VOCAB_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [term if count == PINNED else f"{term}\t{count}" for term, count in ranked]
    VOCAB_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def record(text: str):
    """Passively learn recurring notable words from a finished dictation's final text."""
    if not text:
        return
    words = _WORD_RE.findall(text)
    candidates = set()
    for i, w in enumerate(words):
        if w.lower() in _STOPWORDS or len(w) < 3:
            continue
        # Capitalization alone is ambiguous at sentence-start; require it also be
        # mid-sentence, an acronym, or contain a digit (e.g. "Tekken", "GPT", "Tekken8").
        notable = w[0].isupper() and (i > 0 or w.isupper() or any(c.isdigit() for c in w))
        if notable:
            candidates.add(w)
    if not candidates:
        return
    terms = _load()
    for c in candidates:
        if terms.get(c, 0) != PINNED:
            terms[c] = terms.get(c, 0) + 1
    _save(terms)


def hint(max_terms: int = HINT_TERMS) -> str:
    """Comma-separated list of frequent/pinned words, for biasing STT and cleanup."""
    terms = _load()
    ranked = [t for t, c in sorted(terms.items(), key=lambda kv: -kv[1])
              if c >= MIN_COUNT_TO_SURFACE or c == PINNED]
    return ", ".join(ranked[:max_terms])
