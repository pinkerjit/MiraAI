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

The [MWirelabs Meitei monolingual corpus](https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus) contains 1,766,810 Bengali-script sentences under CC BY-SA 4.0. Commercial use is allowed subject to attribution and ShareAlike. It is **not yet wired into the importer**; a separate bulk-import path is needed to avoid manually uploading thousands of small batches. Keep it separate from Meitei Mayek and Romanized data.

## Not imported

The UKC lexicon, Waseda corpus and SpeeD-TB speech dataset are non-commercial licensed and excluded from commercial Mira builds. The Romanized MIT TTS dataset is held until audio/speaker consent provenance is clarified. See [MANIPURI_OPEN_SOURCE_RESOURCES.md](MANIPURI_OPEN_SOURCE_RESOURCES.md) for the full allowlist and exclusions.

## Current limits

This workflow prepares JSON files only. It does not insert them into the running Mira database, train a language model, or provide verified Meitei speech recognition or synthesis.
