# South Education AI 6.6

English-only edition. Automatic translation and Persian subtitle generation are disabled. Original English titles, descriptions and subtitles are retained. Summaries and educational drafts are generated in English. Publishable educational content is generated only when `permission_status` is manually set to `approved`; `needs_review` is the default and `blocked` is a manual decision.

Run locally with Python 3.12+:

```bash
pip install -r requirements.txt
python main.py
```

YouTube transcript availability may vary in hosted CI environments. A failed transcript download is recorded as unavailable; it does not authorize bypassing platform restrictions.


## English-only mode (6.6)

The pipeline preserves source titles, descriptions, and original English subtitles. Automatic text and subtitle translation are disabled. Summaries, key points, and educational content are generated in English. Educational content generation requires a manually recorded `approved` permission status; `needs_review` and `blocked` are never publishable.
