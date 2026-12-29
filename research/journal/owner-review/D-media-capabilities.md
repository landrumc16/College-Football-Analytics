# Appendix D — What was built, what is experimental, what is future

| Item | Status | Evidence |
|---|---|---|
| Journal preview site: featured, latest, schools, favorites, writer profiles, topics, search, related stories, reading times, permanent URLs, search metadata, accessible footnotes | **Completed** (not published) | `research/journal/preview/`. The browser acceptance (`tests/journal/preview-browser.mjs`) passed at 375, 390, 768 and 1280 px. |
| Listen to articles (browser speech): play, pause, resume, restart, speed, voice choice, pronunciation lexicon, per-writer pace | **Completed** in the preview, at zero cost | The same browser test, with a recording speech stub. Real devices are not tested here. |
| Reader measurement (views, completion, listening, search, favorites, shares) | **Defined, not collected** | `docs/journal/PREVIEW.md`. Joins the consented analytics only after publication approval. |
| Historical classification in the Library (HI cabinet), individual candidate and host evaluations | **Completed**; owner decisions pending | `_knowledge-candidates.json`, `_host-evaluations.json` |
| Brand opportunity research (clickstream plus ten-year durability) | **Completed** | `research/journal/audience/brand-opportunity-2026.json` |
| Storybook sample: script and show notes; offline synthesis with Kokoro-82M (Apache-2.0) on the free runner | **Experiment** | `research/journal/audio/`, workflow `journal-audio-sample.yml`. Run 52619498380 succeeded: a 167-second episode and six voice clips (MP3s in the owner package; not judged by ear here). |
| Podcast distribution (own RSS, Spotify, Apple, YouTube, Amazon) | **Investigated, not activated** | `docs/journal/AUDIO-FEASIBILITY.md` |
| Audio Network, Saturday Fireside | **Future** (roadmap) | `docs/journal/MEDIA-ROADMAP.md` |
