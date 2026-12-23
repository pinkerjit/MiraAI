# Import approved Meitei translation data

The current automated importer uses the English–Meitei Mayek dataset, whose card lists the MIT License. It prepares 10,000 phrase-like and 10,000 sentence-like records. It does not fabricate entries or claim these are dictionary words.

## Hugging Face access

1. Sign in at https://huggingface.co/datasets/DayanandaThokchom/english-TO-meitei-mayek.
2. Review and accept its access conditions yourself.
3. Create a Hugging Face read token at https://huggingface.co/settings/tokens.
4. Add it to the GitHub repository as an Actions secret named `HF_TOKEN`: https://github.com/pinkerjit/MiraAI/settings/secrets/actions.
5. From GitHub Actions, run **Prepare Meitei dataset**: https://github.com/pinkerjit/MiraAI/actions.

Never paste the token into chat or commit it to the repository.

## Import the generated files into Mira

1. Download the workflow artifact `mira-meitei-translation-data`.
2. Open Mira Admin → **30,000-entry dataset**.
3. Import `meitei_phrases_mit.json` and `meitei_sentences_mit.json`.
4. Check the counters and have fluent Meitei speakers review the entries.

The phrase/sentence split is a rough English word-count heuristic, not a linguistic annotation. All records remain unreviewed until reviewed in Mira.

## Other license-compatible source

The [MWirelabs Meitei monolingual corpus](https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus) contains 1,766,810 Bengali-script sentences under CC BY-SA 4.0. Commercial use is allowed subject to attribution and ShareAlike. A streaming importer is now included at `scripts/import_mwirelabs_corpus.py`. It sends small batches to the existing Mira admin API, marks every row unreviewed, and labels the script as Bengali. It does not download the entire corpus into a JSON file. Keep it separate from Meitei Mayek and Romanized data.

Run from a machine/server that can reach Mira after installing `datasets`. The importer now signs in through `POST /api/admin/login`, keeps the HttpOnly admin session cookie, and sends the readable CSRF cookie as `X-CSRF-Token`. If admin TOTP is enabled, provide `MIRA_ADMIN_TOTP_CODE` (or `--totp-code`) for the login:

```bash
export MIRA_URL="https://your-mira-host"
export MIRA_ADMIN_USERNAME="your-admin-user"
export MIRA_ADMIN_PASSWORD="your-admin-password"
python scripts/import_mwirelabs_corpus.py --limit 1000
# After checking the result, omit --limit to stream the full source split.
```

Do not put credentials in Git or chat. The full source is about 277 MB / 1.77 million rows, so importing can take time and should be run against a backed-up server. The importer is not run automatically by GitHub Actions and no live database has been populated by this code change.

## Curate a real word lexicon (CSV)

Mira includes `scripts/validate_meitei_lexicon.py` for human-curated word lists. It requires these CSV columns: `meitei_text,english_text,transliteration,script,category,source,license,notes`. Every row must identify one script (`Meitei Mayek`, `Bengali script`, or `Romanized Manipuri`), an HTTPS source URL, and a license on Mira's commercial-use allowlist. It rejects unknown/non-commercial licenses, script mismatches, empty translations, and duplicate words within a script. It never extracts or invents dictionary words from sentence corpora.

Run:

```bash
python scripts/validate_meitei_lexicon.py your_meitei_words.csv --output-dir data/imported/lexicon
```

The tool creates separate `meitei_words_permissive.json` and `meitei_words_sharealike.json` files plus a manifest. CC BY-SA rows are kept separate from MIT/Apache/BSD/CC0/CC BY rows. Every output record is `entry_type=word` and `review_status=unreviewed`; native-speaker review is still required before trusted use. Empty groups are not written. The validator is an intake safeguard, not proof that the supplied source license or translation is correct; verify rights and content with the source owner before importing.

## Not imported

The UKC lexicon, Waseda corpus and SpeeD-TB speech dataset are non-commercial licensed and excluded from commercial Mira builds. The Romanized MIT TTS dataset is held until audio/speaker consent provenance is clarified. See [MANIPURI_OPEN_SOURCE_RESOURCES.md](MANIPURI_OPEN_SOURCE_RESOURCES.md) for the full allowlist and exclusions.

## Optional Meitei model and OCR components

- [MWirelabs Meitei-RoBERTa](https://huggingface.co/MWirelabs/meitei-roberta) is a Bengali-script masked-language model, not a conversational chat model. Its weights are about 504 MB and the model card lists CC BY-SA 4.0. Evaluate separately before deployment; preserve attribution and ShareAlike obligations.
- [MWirelabs NE-OCR](https://huggingface.co/MWirelabs/ne-ocr) lists CC BY 4.0 and supports Meitei Mayek among other scripts. It is a candidate OCR component only; integration and accuracy validation are not yet implemented.

## Current limits

This workflow prepares JSON files only. It does not insert them into the running Mira database, train a language model, or provide verified Meitei speech recognition or synthesis.
