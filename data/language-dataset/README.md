# Dataset import format

The Admin → **30,000-entry dataset** tab accepts a JSON array of records. See the repository-level `DATASET_SOURCES.md` for source and licensing notes.

Required fields:
- `entry_type`: `word`, `phrase`, or `sentence`
- `meitei_text`: Meitei text
- `english_text`: English meaning/translation
- `source`: source title or contributor/source identifier
- `license`: exact license identifier or terms label

Optional fields:
- `transliteration`, `script` (defaults to `Meitei Mayek`), `category`, `review_status` (defaults to `unreviewed`), `notes`.

The admin import UI submits batches of 500 records. Exact duplicate records of the same type and text pair are skipped. Start with a small sample and inspect the dashboard before importing a large file.
