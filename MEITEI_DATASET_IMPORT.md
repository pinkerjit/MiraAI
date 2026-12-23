# Import the two Meitei language resources

The importer prepares up to **10,000 word records, 10,000 phrase records and 10,000 sentence records** as JSON files for the Mira Admin → 30,000-entry dataset importer.

## 1. Hugging Face English ↔ Meitei Mayek corpus (MIT)

1. Sign in at https://huggingface.co/datasets/DayanandaThokchom/english-TO-meitei-mayek.
2. Review and accept the dataset's access/contact-sharing conditions yourself. Mira cannot accept account terms or share your Hugging Face details on your behalf.
3. On the computer running Mira, install the optional dataset library and sign in:

   ```bash
   pip install datasets
   huggingface-cli login
   ```

4. Run:

   ```bash
   python scripts/prepare_meitei_datasets.py --output-dir data/imported --skip-ukc
   ```

This prepares 10,000 phrase-like and 10,000 sentence-like parallel examples. Phrase vs sentence is a rough length-based classification and must be reviewed by fluent speakers. Retain MIT attribution.

## 2. Manipuri UKC Lexicon (CC BY-NC-SA 4.0)

The catalog lists 10,575 words and an LMF XML ZIP. Run without --skip-ukc to download and parse it:

```bash
python scripts/prepare_meitei_datasets.py --output-dir data/imported
```

The generated meitei_words_ukc_noncommercial.json is explicitly marked **CC BY-NC-SA 4.0**. It is non-commercial and share-alike. Keep it separate from commercial products/services; obtain permission or replace it with a commercially compatible lexicon before monetizing Mira. Imported records remain unreviewed.

## 3. Import into Mira

1. Open the Mira Admin page and sign in.
2. Choose **30,000-entry dataset**.
3. Import each JSON file separately. The admin importer sends batches of 500 and skips exact duplicates.
4. Check the word / phrase / sentence counters. Have a fluent Meitei speaker review records before marking them reviewed.

Expected target after successful import: 10,000 words, 10,000 phrases and 10,000 sentences. Generated data files stay local and are not committed to Git, avoiding republication of third-party datasets without deliberate review.

## Quality and license safeguards

- Phrase/sentence classification is heuristic, not a linguistic annotation supplied by the source.
- The UKC word list is not licensed for commercial use under its listed CC BY-NC-SA terms.
- All entries start as unreviewed; do not treat machine-aligned text as a validated dictionary.
- This is text data for Mira's language database, not a trained speech recognition or speech synthesis model.
