# Manipuri / Meitei resources approved for Mira AI

Mira's policy is to use only resources with a clear license that permits commercial use, redistribution and modification, subject to its conditions. "Free to download" is not enough.

## Approved for integration

| Resource | License | What Mira can use | Conditions |
|---|---|---|---|
| [English–Meitei Mayek translation dataset](https://huggingface.co/datasets/DayanandaThokchom/english-TO-meitei-mayek) | MIT | 461,345 parallel English–Meitei Mayek pairs | Gated: accept Hugging Face conditions and use an authenticated read token. Preserve MIT attribution. |
| [Meitei monolingual corpus – MWirelabs](https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus) | CC BY-SA 4.0 | 1,766,810 Bengali-script Meitei sentences | Commercial use is allowed, but attribution and ShareAlike obligations apply. Keep this corpus and adaptations clearly identified and review downstream licensing before mixing it into a model or dataset. A streaming API importer is included. |
| [Meitei-RoBERTa – MWirelabs](https://huggingface.co/MWirelabs/meitei-roberta) | CC BY-SA 4.0 | Optional Bengali-script Meitei masked-language model (about 504 MB weights) | Candidate for separate evaluation, not a chat LLM. Preserve attribution and ShareAlike; do not install by default or mix its outputs into Mayek data. |
| [NE-OCR – MWirelabs](https://huggingface.co/MWirelabs/ne-ocr) | CC BY 4.0 | Optional OCR for Meitei Mayek and other Northeast Indian scripts | Commercial use is permitted with attribution. Candidate component only; needs separate installation, validation and integration work. |
| [ManipuriGPT project and 135M base model](https://github.com/NansKong/ManipuriGPT-Foundational-Language-) | Project/model cards state Apache-2.0 | Candidate model/code for evaluation | **Hold before bundling or deployment:** its stated training corpus is CC BY-NC 4.0. Obtain written clarification that the released weights may be used commercially and that the upstream training-data rights permit this. |
| [ManipuriGPT tokenizer](https://huggingface.co/nanskong/ManipuriGPT-Tokenizer-v1) | Apache-2.0 on model card | Candidate Meitei Mayek/Bengali/Romanized tokenizer | **Hold pending provenance clarification:** tokenizer was trained on the project's CC BY-NC corpus. Do not bundle until upstream confirms the license covers the tokenizer independently. |

## Excluded from commercial Mira builds

- [SpeeD-TB Meitei speech dataset](https://huggingface.co/datasets/speed-tb/meetei): CC BY-NC-SA 4.0; non-commercial only.
- [Waseda Manipuri resources](https://lepage-lab.ips.waseda.ac.jp/projects/meiteilon-manipuri-language-resources/): CC BY-NC 4.0; non-commercial only.
- [Manipuri UKC Lexicon](https://datascientiafoundation.github.io/LiveLanguage/resources/16f09a4b-dbe9-42b2-b8f4-0222cca76239/output-mni.zip): CC BY-NC-SA 4.0; non-commercial only.
- [IIIT Manipur WordNet project](https://iiitmanipur.ac.in/pages/center/rnd/projects.php): project is described publicly, but a reusable data license has not been verified.
- [Manipuri TTS Romanized dataset](https://huggingface.co/datasets/DayanandaThokchom/TTS-dataset-Manipur-latin): dataset card says MIT, but access is gated and the available card does not establish sufficient speaker/audio consent provenance. Hold audio import until those rights are clarified.
- OCR and multimodal repositories without a verified license and data provenance are not imported.

## Word lexicon intake

The repository includes `scripts/validate_meitei_lexicon.py` to validate human-curated word CSV files. It keeps Meitei Mayek, Bengali-script and Romanized entries distinct, checks that the script label matches the Unicode content, requires HTTPS source attribution and an approved commercial-use license, rejects duplicates, and separates CC BY-SA output from other approved licenses. It does not generate dictionary entries from corpus tokens.

## Script and quality safeguards

- Keep Meitei Mayek, Bengali script and Romanized text separately labelled; never silently transliterate or merge them.
- Store source URL, license, script and version with each entry.
- New records must be marked `unreviewed`; require fluent-speaker review before marking trusted.
- MIT and Apache require preserving license/copyright notices. CC BY-SA requires attribution, indication of changes and ShareAlike for adaptations.
- Do not train speech models on audio without documented speaker consent and rights for the intended use.

## Translation and model status

The English–Meitei Mayek parallel dataset is suitable for retrieval-based exact matches and future model training, but no trained translation model is included by default. The Bengali-script MWirelabs resource is monolingual and does not supply aligned English translations. Romanized Manipuri translation and script conversion require separately licensed, aligned and native-speaker-reviewed resources. NE-OCR remains a candidate component and is not integrated into the running app.

## Import status

The existing GitHub Actions preparation workflow prepares 10,000 phrase-like and 10,000 sentence-like records from the MIT translation dataset. It does not populate the live SQLite database automatically. The 1.77M-row CC BY-SA corpus is approved for a separate bulk-import pipeline; it has not yet been imported. No 30,000-entry completion is claimed.
