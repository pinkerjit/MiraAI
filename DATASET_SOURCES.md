# Meitei / Manipuri language dataset plan

Mira's target is **30,000 reviewed-ready records**:

| Type | Target | What belongs here |
|---|---:|---|
| Words | 10,000 | One lexical item, with a meaning |
| Phrases | 10,000 | Short multi-word expressions |
| Sentences | 10,000 | Complete example or parallel sentences |

## Important status

The database, batch-import API and admin dataset browser are implemented. **The 30,000 records have not yet been populated.** Do not describe the target as completed until the dashboard counts show 10,000 / 10,000 / 10,000. All imports start as `unreviewed`; a fluent Meitei speaker should review meaning, script and transliteration before records are marked reviewed.

## Candidate source resources and license checks

1. **English ↔ Meitei Mayek Translation Dataset** — [Hugging Face dataset](https://huggingface.co/datasets/DayanandaThokchom/english-TO-meitei-mayek). Its dataset card reports 461,345 parallel examples, Meitei Mayek script, MIT license, and fields `english` and `meitei_mayek`. The repository currently requires users to agree to share contact information before accessing files. Review and comply with those access conditions, preserve attribution, and retain the source/license in each imported record. It is a sentence/translation source, not a validated dictionary. Do not mechanically relabel full sentences as words.
2. **Manipuri UKC Lexicon** — [DataScientia record](https://datascientiafoundation.github.io/LiveLanguage/datasets/mni-ukc-lexicon-/). It reports 10,575 words, but the listed license is **CC BY-NC-SA**. This is non-commercial and share-alike; do not include it in a commercial Mira distribution or paid dataset without checking the license and obtaining appropriate permission.
3. **EM Corpus (Waseda University)** — [Meiteilon language resources](https://lepage-lab.ips.waseda.ac.jp/projects/meiteilon-manipuri-language-resources/). It reports 124,975 aligned Manipuri-English sentence pairs, but the page lists **CC BY-NC 4.0**. Treat as non-commercial only unless separate permission is obtained.
4. **LDC-IL Manipuri corpora** — [LDC-IL catalogue](https://data.ldcil.org/manipuri-parallel-text-corpus-linguistic-features-and-structures). These are promising official resources, but use is governed by the provider's undertaking/terms and may require payment. Do not redistribute without checking the exact undertaking.

## Import format

Upload a JSON array in the Admin → 30,000-entry dataset tab. Each item must contain:

```json
[
  {
    "entry_type": "sentence",
    "meitei_text": "Meitei text in its original script",
    "english_text": "English translation",
    "transliteration": "",
    "script": "Meitei Mayek",
    "category": "daily conversation",
    "source": "Dataset title or contributor/source ID",
    "license": "MIT",
    "review_status": "unreviewed",
    "notes": ""
  }
]
```

Allowed `entry_type`: `word`, `phrase`, `sentence`. Allowed review states: `unreviewed`, `reviewed`, `needs_correction`. Import in batches of up to 500; exact duplicates are skipped. Keep source and license fields accurate; never claim a source is MIT unless its own license says so.

## Quality rules

- Keep Meitei Mayek and Bengali-script Meitei distinct; do not silently mix scripts.
- Preserve source text exactly, then store normalization/transliteration separately.
- Do not fabricate translations or transliterations to hit a numeric target.
- Separate words, phrases and complete sentences. A sentence may contain many words; it is not a dictionary entry.
- Record dialect/region and contributor attribution where consent allows.
- Use native-speaker review for spelling, meaning, naturalness and script.
- Do not use contributed private chats, voice recordings or personal data without explicit, informed permission.
- This text dataset is for search/reference and future language tooling. It does not itself train STT/TTS models.
