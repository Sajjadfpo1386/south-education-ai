# South Education AI 6.7 — English-only

South Education AI collects educational video metadata from configured channel feeds, retrieves available original English transcripts, classifies and summarizes English source text, and archives records. It creates an educational draft only after a human manually marks a video as `approved`.

## Permission states

- `needs_review`: default for new or unverified records. No publishable educational draft is created.
- `approved`: a human decision after checking the source license and its conditions.
- `blocked`: a human decision. The record remains in the archive and is excluded from content creation.

License phrase detection is informational only. It never approves or blocks a record. A detected Creative Commons label is not proof that the uploader owns the rights or that the intended use is permitted.

## English-only behavior

- Original English titles and descriptions are retained.
- Classification, summaries, key points, and educational drafts are generated in English.
- Original English subtitles are retained; subtitle translation is disabled.
- Legacy Persian fields are removed from the active video database during migration. Old educational drafts and non-English summaries are moved to legacy/archive fields rather than treated as publishable English content.
- Translation and title-normalization modules are not included in the execution path.

## Run locally

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

## GitHub Actions

The scheduled workflow validates Python syntax, runs policy tests, executes the pipeline, and commits database/subtitle changes. It does not publish videos automatically.

YouTube may restrict transcript retrieval from hosted CI IP addresses. A transcript retrieval failure is not a license failure. Use an authorized transcript source or upload an English SRT manually; do not bypass access controls.

## Manual permission review

List records awaiting review:

```bash
python manage_permissions.py list
```

Approve only after personally verifying the original license and its conditions:

```bash
python manage_permissions.py approve VIDEO_ID --license-name "CC BY 4.0" --source-url "https://example.org/license" --commercial-use yes --redistribution yes --confirm
```

Block a record only by an explicit human decision:

```bash
python manage_permissions.py block VIDEO_ID --note "Permission not granted" --confirm
```

The pipeline itself never changes `needs_review` into `approved` or `blocked`.
