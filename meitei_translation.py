"""Conservative phrase-level retrieval for English-to-Meitei translation."""
import re
import unicodedata

# Preserve original text spans while normalizing equivalent Unicode forms for matching.
_WORD = re.compile(r"[^\W_]+(?:['’‘ʼ＇\-‐‑‒–—][^\W_]+)*", re.UNICODE)
_TOKEN_TRANSLATION = str.maketrans({
    "’": "'", "‘": "'", "ʼ": "'", "＇": "'",
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-",
})


def _normalize_token(value):
    return unicodedata.normalize("NFKC", value or "").translate(_TOKEN_TRANSLATION).casefold()


def _tokens(value):
    return [_normalize_token(match.group(0)) for match in _WORD.finditer(value or "")]


def _phrase_boundary_is_clean(matches, left_index, right_index, text):
    """Only compose adjacent words separated by whitespace, never punctuation."""
    for index in range(left_index, right_index - 1):
        between = text[matches[index].end():matches[index + 1].start()]
        if not between or not between.strip(" \\t") == "":
            return False
    return True


def translate_english_segments(text, entries, target_script):
    """Compose longest reviewed phrase matches without swallowing punctuation."""
    if target_script not in {"Meitei Mayek", "Bengali script", "Romanized Manipuri"}:
        return None
    candidates = {}
    for entry in entries:
        target = (entry.get("transliteration") if target_script == "Romanized Manipuri"
                  else entry.get("meitei_text"))
        if not target or entry.get("review_status") != "reviewed":
            continue
        if target_script != "Romanized Manipuri" and entry.get("script") != target_script:
            continue
        words = tuple(_tokens(entry.get("english_text", "")))
        if words:
            candidates.setdefault(words, {})
            candidates[words].setdefault(target.strip().casefold(), {
                "target": target.strip(), "source_name": entry.get("source", ""),
                "license": entry.get("license", ""), "entry_type": entry.get("entry_type", "")
            })
    ambiguous_keys = {key for key, values in candidates.items() if len(values) > 1}
    index = {key: next(iter(values.values())) for key, values in candidates.items()
             if len(values) == 1}
    matches = list(_WORD.finditer(text))
    if not matches or (not index and not ambiguous_keys):
        return None
    segments, output = [], []
    cursor = position = matched_words = matched_phrases = ambiguous_matches = 0
    while position < len(matches):
        best = None
        best_end = position
        ambiguous_end = position
        for end in range(len(matches), position, -1):
            key = tuple(_normalize_token(m.group(0)) for m in matches[position:end])
            if key in ambiguous_keys and _phrase_boundary_is_clean(matches, position, end, text):
                ambiguous_end = end
                break
        for end in range(len(matches), position, -1):
            key = tuple(_normalize_token(m.group(0)) for m in matches[position:end])
            if key not in index:
                continue
            if not _phrase_boundary_is_clean(matches, position, end, text):
                continue
            best, best_end = index[key], end
            break
        # A longer ambiguous phrase takes precedence over any shorter match.
        if ambiguous_end > best_end:
            best = None
            best_end = ambiguous_end
            ambiguous_matches += 1
        start_char = matches[position].start()
        if start_char > cursor:
            gap = text[cursor:start_char]
            output.append(gap)
            if gap.strip():
                segments.append({"source": gap, "result": gap, "translated": False})
        if best:
            end_char = matches[best_end - 1].end()
            source_chunk = text[start_char:end_char]
            output.append(best["target"])
            segments.append({"source": source_chunk, "result": best["target"], "translated": True,
                             "source_name": best["source_name"], "license": best["license"],
                             "entry_type": best["entry_type"]})
            matched_words += best_end - position
            matched_phrases += 1
            cursor, position = end_char, best_end
        elif ambiguous_end > position:
            end_char = matches[ambiguous_end - 1].end()
            source_chunk = text[start_char:end_char]
            output.append(source_chunk)
            segments.append({"source": source_chunk, "result": source_chunk, "translated": False,
                             "ambiguous": True})
            cursor, position = end_char, ambiguous_end
        else:
            end_char = matches[position].end()
            source_chunk = text[start_char:end_char]
            output.append(source_chunk)
            segments.append({"source": source_chunk, "result": source_chunk, "translated": False})
            cursor = end_char
            position += 1
    if cursor < len(text):
        tail = text[cursor:]
        output.append(tail)
        if tail.strip():
            segments.append({"source": tail, "result": tail, "translated": False})
    matched_words = sum(len(_tokens(s["source"])) for s in segments if s["translated"])
    if matched_words == 0 and ambiguous_matches == 0:
        return None
    total_words = len(matches)
    unmatched_words = total_words - matched_words
    unmatched_segments = sum(
        1 for segment in segments
        if not segment["translated"] and _tokens(segment["source"])
    )
    coverage_percent = round((matched_words / total_words) * 100, 2) if total_words else 0.0
    return {
        "result": "".join(output), "segments": segments, "matched_words": matched_words,
        "total_words": total_words, "unmatched_words": unmatched_words,
        "matched_phrases": matched_phrases, "unmatched_segments": unmatched_segments,
        "ambiguous_phrases": ambiguous_matches,
        "coverage_percent": coverage_percent,
        "complete": matched_words == total_words,
        "method": "reviewed_parallel_corpus_phrase_segments",
        "review_status": "reviewed_source_segments_with_untranslated_gaps",
        "target_script": target_script,
        "warning": ("Some reviewed English phrases have conflicting target translations and were left unchanged. "
                    "Resolve these records through human review. " if ambiguous_matches else "") +
                   "Partial corpus retrieval, not a general translation model. Unmatched text is preserved unchanged; review with a fluent Meitei speaker."
    }
