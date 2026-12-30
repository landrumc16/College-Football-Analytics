# Journal Audio and Storybook: zero-cost feasibility (2026-12-31)

> **Update (2026-12-30): voice casting correction.** The owner accepted the Kokoro sample below as a technical proof of
> concept and rejected its voices for production (too young; lacking maturity, authority and character; British
> accents; differentiated only by pitch and speed). All six writers are to be mature male American voices.
> Designed-voice auditions from two open models, Maya1 and Qwen3-TTS (both Apache-2.0, free runner), are in
> `docs/journal/VOICE-CASTING.md`. Production audio waits for the owner's casting decision and is deferred for any
> writer for whom no candidate meets the standard.

**Status.**
- *Completed:* browser narration, built into the preview.
- *Experiment:* offline synthesis of one Storybook sample.
- *Proposal:* the distribution options below. Nothing is published or distributed. No accounts were created and nothing was paid for.

## 1. Listen to articles: browser speech (implemented in the preview)

Every preview article has *Listen*, *Pause / Resume*, *Restart*, a *Speed* choice (0.75×–1.5×) and a *Voice* choice. These use the reader's own device voices through the Web Speech API, at zero cost to the Institute.

**Pronunciation.**
- `operations/journal/pronunciation.json` is applied before speaking:
  - school abbreviations (*Texas A and M*, *N C double A*, *you-tep*);
  - names (*Bee-voh*, *ROCK-nee*);
  - scores (*35-13* read *35 to 13*), yards, dollars and "No.".
- Footnote markers are not read.
- Entries marked `verify` (Dorais, Cochems, Cawthon) are best guesses awaiting confirmation.

**The six writers.** Each has its own pace and pitch:
- the Bard slower and lower;
- the Old Sportswriter quicker;
- the Folklorist slightly brighter.

Where a device offers several voices, each writer defaults to a different one, and the reader's choice per writer is remembered. These are settings of generic device voices. No setting imitates a real broadcaster or writer.

**Limitations found:**

| Limitation | Effect | Mitigation |
|---|---|---|
| Voice availability differs by device | Desktop Chrome and Edge have several English voices; Android usually one or two; iOS Safari a set of system voices; some Linux browsers none | Voice list built from the device; controls hidden if speech is unavailable |
| Consistency | The same writer sounds different on different devices | Accepted for a free feature; offline audio (below) is the only route to a consistent voice |
| Background playback | Speech stops when the page is left. On many phones it also stops when the screen locks. It is not a media stream, so there are no lock-screen controls | Documented; pre-rendered audio files would solve it |
| Long utterances | Some engines cut speech after about 15 seconds | Paragraphs split into sentence groups of 220 characters or fewer |
| Pause | `speechSynthesis.pause()` is unreliable on Android | Pause cancels and Resume restarts the current paragraph |
| Recording | The Web Speech API cannot export audio, and device voices' licences generally forbid redistribution | Browser speech is live-only and cannot make a podcast |

## 2. Storybook sample: offline open-source synthesis (experiment)

**Script.** `research/journal/audio/storybook-001-the-brand-came-second.md` runs 2 minutes 47 seconds as synthesized. It was written for listening, not read from the article: short sentences, spoken numbers, the dispute told as a story, and no footnote markers. Its show notes cite the same research claims as the article. It ends with an AI and synthetic-voice disclosure.

**Synthesis.**
- *Model:* Kokoro-82M, open weights under Apache-2.0, which permits commercial use.
- *Where it runs:* the free GitHub-hosted runner, through the dispatch-only workflow `journal-audio-sample.yml`.
- *How:* `python -m cfb_journal.narration sample`.
- *Output:* the episode in the Folklorist's voice, plus six short clips, one per writer voice. Encoded as MP3, uploaded as a 90-day artifact, and also printed to the run log so a reviewer without artifact access can rebuild the files.
- *Pronunciation:* the same lexicon as the browser.

**Result.** Run 52619498380 succeeded on the free runner. It produced:
- the episode, 167 seconds;
- six clips of 8–10 seconds, one per writer, each using a different Kokoro voice at a different pace.

The receipt, with file hashes, is in `research/journal/audio/storybook-001-receipt.json`. The levels are normal (mean −26 dB, peak −3 dB) with no gaps longer than 2 seconds. Listening quality has **not** been judged by ear in the development environment; the owner review package includes the MP3s for that. The MP3s are not committed to the repository.

**Cost.** Zero. Public-repository Actions minutes are free, the model is downloaded at run time, and nothing is stored beyond the artifact.

**Dependency note.** The first run failed because the current PyTorch had removed a function an upstream text library still uses. PyTorch (2.6.0), Kokoro (0.9.4) and transformers (4.51.3) are now pinned.

## 3. Hosting and distribution options (investigated, not activated)

| Option | Cost | Notes |
|---|---|---|
| The Journal's own site (MP3 plus RSS on existing static hosting) | None at small scale | A 4-minute episode at 64 kbps is about 2 MB. Repository and Pages size limits make this suitable for a few dozen episodes, not a large archive. |
| Spotify for Creators | Free | Hosting plus distribution. Needs an account and agreement to its terms (owner authorization). |
| Apple Podcasts | Free listing | Needs an Apple account and a hosted RSS feed. |
| YouTube | Free | Audio with a static image. Needs an account; terms review. |
| Amazon Music | Free listing | Through a host's RSS feed. |
| Cloud object storage | Free tiers exist but usually require a payment method on file | Not pursued: no new financial commitments. |

**Commercial permissions to settle before regular production:**
- the voice model's licence (Kokoro: Apache-2.0, acceptable);
- any music, which must be original or licensed (none used);
- AI and synthetic-voice disclosure wording;
- each platform's terms.

## 4. Recommendation

1. **Ship browser narration with the Journal (Stage C at zero cost).** It is built and tested, and it needs no infrastructure.
2. **Judge the offline sample's quality before anything else.** If the owner finds it acceptable, pre-render audio for the Daily Feature only after Journal readership shows demand. Host on the existing site while volume is small.
3. **Start a regular Storybook series only after all four conditions hold:** the gates in `docs/journal/MEDIA-ROADMAP.md` are met, distribution accounts are authorized, and the cost per episode is known (currently none beyond review time).
