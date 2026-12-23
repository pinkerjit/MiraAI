# Open-source Manipuri / Meitei resources for Mira AI

This catalogue records external resources worth evaluating for Mira AI. A public repository or dataset is **not automatically safe to import**: verify the exact license, source provenance, script, quality, and any access conditions before redistribution, training, or commercial use.

## Recommended resources

| Resource | What it offers | License / access notes | Suggested Mira use |
|---|---|---|---|
| [ManipuriGPT – foundation language project](https://github.com/NansKong/ManipuriGPT-Foundational-Language-) | Multi-script Manipuri ecosystem covering Meitei Mayek, Bengali-script and Romanized text; links to corpus, tokenizer and a 135M base model | Check each linked model/dataset card and its license independently. The linked corpus is marked CC BY-NC 4.0, so it is **not cleared for commercial use**. | Evaluate tokenizer and model in an isolated experiment; do not replace Mira's default model until benchmarked. |
| [ManipuriGPT corpus](https://huggingface.co/datasets/nanskong/ManipuriGPT-Corpus-v1.0) | Curated multi-script corpus for language-model research | CC BY-NC 4.0: non-commercial restriction. | Research/evaluation only unless separate commercial permission is obtained. |
| [ManipuriGPT tokenizer](https://huggingface.co/nanskong/ManipuriGPT-Tokenizer-v1) | SentencePiece tokenizer for Manipuri and related scripts | Model card lists Apache-2.0; verify the current card before packaging. | Candidate tokenizer for a future Meitei-aware model pipeline. |
| [English–Meitei Mayek translation dataset](https://huggingface.co/datasets/DayanandaThokchom/english-TO-meitei-mayek) | 461,345 English–Meitei Mayek parallel examples | Dataset card lists MIT; gated access requires accepting its conditions and authenticating to download. | High-priority candidate for translation experiments and the existing dataset importer. |
| [Meitei monolingual corpus – MWirelabs](https://huggingface.co/datasets/MWirelabs/meitei-monolingual-corpus) | About 1.77 million Bengali-script Meitei sentences | CC BY-SA 4.0; attribution and share-alike obligations apply. Check compatibility before combining with other data. | Candidate for Bengali-script language modelling, subject to license review. |
| [Manipuri TTS speech dataset (Romanized)](https://huggingface.co/datasets/DayanandaThokchom/TTS-dataset-Manipur-latin) | Audio and Romanized text pairs for speech research | Dataset card lists MIT. Verify audio provenance and speaker consent terms before using recordings. | Evaluate for ASR/TTS research; Romanized text is not Meitei Mayek. |
| [SpeeD-TB Meitei narration](https://huggingface.co/datasets/speed-tb/meetei) | Meitei speech transcription resource; project describes a larger speech collection | Dataset card lists CC BY-NC-SA 4.0. Non-commercial/share-alike restrictions apply. | Research/evaluation only unless separately licensed; verify the full dataset's access conditions. |
| [Waseda Meiteilon resources](https://lepage-lab.ips.waseda.ac.jp/projects/meiteilon-manipuri-language-resources/) | Parallel corpus, monolingual corpus, EM-ALBERT and FastText resources | CC BY-NC 4.0 according to the project page. | Research only unless separate permission is obtained. |
| [Manipuri multimodal dataset – MnMultimodal](https://github.com/LSMeetei/MnMultimodal) | Image, English caption, Manipuri translation and speaker audio | Repository asks users to request access to the full dataset; review its license and approval before use. | Potential multimodal research source after access and rights review. |
| [Manipuri OCR / NMT – BTP2020](https://github.com/Sanaj2060/BTP2020) | Tesseract OCR and Bengali-script to Meitei Mayek transliteration/NMT experiment | Inspect repository license, training-data rights and model quality before reuse. | Candidate for a later OCR/transliteration module, not yet production-ready. |
| [Meitei Mayek OCR notebook](https://github.com/Anshu404/NLP_MEITI_MAYEK) | CRNN OCR notebook and vocabulary/checkpoint assets | Verify repository license and dataset provenance before reuse. | Research candidate for document digitization. |
| [IIIT Manipur WordNet project](https://iiitmanipur.ac.in/pages/center/rnd/projects.php) | Completed multilingual WordNet covering Manipuri Bengali/Meitei Mayek and several Manipur languages; reports lexical and synset resources | The institutional project page describes the work; obtain the actual data license/terms before copying or redistributing data. | Explore as a dictionary/semantic relation source after rights and download verification. |

## Integration policy

1. Keep every source in its original script and preserve source, license, version, and attribution metadata.
2. Do not merge Bengali-script, Meitei Mayek, and Romanized records as if they were the same writing system. Store script explicitly.
3. Do not train on speech recordings without documented speaker consent and permitted usage rights.
4. Keep non-commercial resources out of any commercial Mira AI distribution unless written permission or a compatible replacement license is obtained.
5. Import in small batches, deduplicate, and mark entries as unreviewed; require fluent-speaker review before treating translations or dictionary records as trusted.
6. Treat external pretrained models and tokenizers as experimental until Mira-specific evaluation confirms quality, performance, and license compatibility.

## Current status

This file is a resource catalogue only. It does **not** download datasets, add records to Mira's SQLite database, change the active LLM/tokenizer, or claim that Meitei speech recognition/synthesis is working. The 30,000-entry target remains a separate import-and-review task.
