# WP-6 corrections, 2026-12-21

This file corrects `wp6-hardening-plan.md`. The plan is not edited.

1. **Ingest sha256 values.** The plan (lines 9 and 33) says the 18 ingest sha256 values "match the brief". The brief lists no sha256 for the ingest files. The 18 values were checked against the base blobs at `c9e108bc20bfd83a5a5761248265b3b7c836916f` with `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path>`. They match those blobs. They were not checked against the brief.
