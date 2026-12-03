# South Education AI 6.6 — English-only

Collects educational video metadata, downloads available original English transcripts, classifies and summarizes English text, preserves archive records, and creates educational drafts only after a manual `approved` permission decision.

## Permission states
- `needs_review`: default; no publishable content is created.
- `approved`: set only by a human after checking permission.
- `blocked`: set only by a human; record remains archived and is not processed for publication.

License phrase detection is informational only and never grants permission. Automatic publishing is disabled.

## Run
`pip install -r requirements.txt` then `python main.py`.

YouTube may restrict transcript retrieval from hosted CI IPs. Such failures are recorded per video and should not be treated as permission failures. Use an authorized transcript source or upload an English SRT manually.
