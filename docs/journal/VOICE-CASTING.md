# Journal voice casting (2026-12-30)

**Update (2026-12-30): the owner has chosen the cast.** Selections, full recordings and results are in `docs/journal/VOICE-PRODUCTION.md`.

**Status at casting.** The auditions are produced; the casting decision is the owner's.
- *Experiment, not production.* Nothing is published or distributed, and nothing was paid for.
- *The previous Kokoro voices are rejected for production.* The owner found them too young, lacking authority and character, partly British, and differentiated only by pitch and speed.

## The brief

All six permanent writers are **male American voices**: mature, deep, resonant, authoritative and distinctive.
- *Accents:* Southern, Southwestern, Midwestern and neutral American.
- *Avoid:* British accents, youthful voices, caricature, artificial gravel and generic announcer delivery.
- *Originality:* every voice is an original fictional identity. Nothing is cloned or imitated.
- *Scope:* this rule does not bind future Saturday Fireside fiction.

| Writer | Perceived age | Primary accent asked for | Alternate accent asked for |
|---|---|---|---|
| The Old Sportswriter | 65–75 | Light Southern | Soft West Texas |
| The Chronicler | 55–70 | Neutral General American | Mild Midwestern |
| The Bard | 50–65 | General American, faint Southern warmth | Unexaggerated Southern (Tennessee) |
| The Folklorist | 50–65 | Gentle West Texas (Southwestern) | Southern hill country |
| The Strategist | 45–60 | Plain Midwestern | Light Texas |
| The Investigator | 40–55 | Neutral American | Neutral Midwestern |

The exact descriptions are in `research/journal/audio/casting/auditions.json`.

## How the auditions were made

**One passage per writer.** Each writer's three auditions read the same passage: 85–119 words, roughly 35–50 seconds. The passage is verbatim from that writer's already-reviewed Journal article. The pronunciation lexicon is applied before synthesis.

**Voices designed from words.** Each voice is designed from a written description of age, accent, timbre, pace and character. No recording of any person is used as a reference, so no voice can be a clone of a real person.

**The three auditions for each writer:**
- **A Maya1 voice** from the primary description.
- **A Qwen3-TTS voice** from the same description.
- **A second Qwen3-TTS voice** that explores the alternate regional accent.

On the listening page they appear as auditions A, B and C. The order rotates from writer to writer, so the owner hears them before knowing which model made which.

**Takes.** Up to two takes each. The one with the lowest transcription error was kept, so the choice is never a judgment of taste. Every take is recorded in the run log.

**Where it ran.** The dispatch-only workflow `journal-audio-sample.yml` (`mode=casting`), one free GitHub-hosted 4-core CPU job per audition, all in parallel. Runs: 52667233807 (Maya1, Qwen3 and the Kokoro roster) and 52668435486 (alternate accents).

**Kokoro, re-evaluated.** All nine of Kokoro's American male stock voices read one identical line, for reference.

## Models evaluated

| Model | License (commercial use) | What it offers | Result |
|---|---|---|---|
| **Maya1** (maya-research, 3B) | Apache-2.0. Codec: SNAC, MIT | Voice design from a description, including age and accent. No cloning. | **Audition candidate.** The deepest voices measured, median pitch 78–101 Hz. About 35–47 seconds of computing per second of audio on the free runner. |
| **Qwen3-TTS VoiceDesign** (Alibaba Qwen, 1.7B) | Apache-2.0 | Voice design from a description. A designed voice can be fixed and reused through the same family's Base model. | **Audition candidate** (two per writer). Median pitch 95–128 Hz. About 6–9 seconds of computing per second of audio. |
| **Kokoro-82M** | Apache-2.0 | 9 American male stock voices. Fast. | **Reference only.** It is the model behind the voices the owner rejected. Median pitch 87–158 Hz, and quick, at 138–185 words a minute. |
| **Parler-TTS Large v1** (2.2B) | Apache-2.0 | Voice from a description | **Failed here.** After one recovery attempt, it still produced audio with no detectable speech on the CPU runner: empty transcripts, no pitch. Runs 52666440136 and 52667202014. Not pursued. |
| XTTS-v2, F5-TTS, Fish Speech, Spark-TTS, IndexTTS | Non-commercial, or revenue-capped | — | **Excluded** by license |
| Chatterbox, Orpheus, Dia, Kyutai, VoxCPM | Permissive, but built around cloning from a reference recording, or with attribution or upstream-model terms | — | **Not used.** Cloning a real person is prohibited. Using a reference would need a synthetic reference first, which Qwen3 already provides. |
| Paid voice services | — | — | **Excluded:** no spending |

*Upstream terms to confirm before any production use:*
- whether Maya1's weights carry any terms from a base model;
- each model card's current license text.

The model cards could not be opened from the development environment; their licenses were confirmed from search results and the projects' published READMEs.

## Measured results

Objective measures only, from Whisper `base.en` (MIT; evaluation only) and pYIN pitch tracking:
- **Transcription error.** Every kept audition was understood with at most 6.5% word error (most at 0–4%). Every audition says the passage it was given.
- **Pitch.**
  - Maya1: 78–101 Hz median, the deepest.
  - Qwen3: 95–128 Hz.
  - Kokoro's men: 87–158 Hz.

  Lower pitch is not the same as maturity, but voices the owner heard as too young sat at the upper end of that range.
- **Pace** ranged from 113 words a minute (the Bard, as asked) to about 178. Neither model reliably slows down on request: the Qwen3 Old Sportswriter came out at 176 words a minute despite "relaxed".

*What the measures cannot judge:* perceived age, accent authenticity, warmth, character or caricature. **Nobody on the development side could listen to the auditions.** Those judgments are the owner's.

## Production requirements, time and cost (if a voice is cast)

**Computing.** A free GitHub-hosted runner (4 cores, 16 GB) is enough; no GPU and no paid service is needed. Public-repository runner minutes are free.

| | Qwen3-TTS | Maya1 |
|---|---|---|
| Time for a Daily Feature (about 600 words, about 4 minutes of audio) | 25–40 minutes | 2.5–3 hours, splittable across parallel jobs |
| Weights download per run | About 4.5 GB | About 6.6 GB |
| Storage | MP3 at 64 kbps, about 0.5 MB a minute | Same |

At small volume the audio can be hosted on the existing static site (see `AUDIO-FEASIBILITY.md`).

**Operating cost:** none at Journal volumes on free runners.

## Limitations that matter for casting

1. **A designed voice is not yet a fixed voice.** Both models sample a new voice each time they are called, even from the same description.
   - Qwen3 voices can be made permanent through the model's documented design-then-reuse workflow. The designed clip becomes the voice prompt for the Qwen3 Base model. That prompt is the Institute's own synthetic voice, not a real person's.
   - Maya1 has no such mechanism. A Maya1 voice would vary from article to article.
   - **A Maya1 choice therefore needs a consistency test before it could be used in production.**
2. **Long pieces.**
   - Maya1 generated each passage in one pass. A full article would need several passes, and the voice can drift between them.
   - Qwen3's fixed-voice route avoids this.
3. **Accent fidelity is uncertain.** Regional accents are requested in words; the models were not trained on labelled American regional speech, and Qwen3's training is weighted toward Chinese and general English. Expect light, generic accents rather than authentic regional speech.
4. **Pace and pauses are only partly controllable.** Measured pace often ignored "slow" or "relaxed".
5. **Device narration in the preview.** The in-browser *Listen* button now prefers American English voices whose names are known male device voices, and never rotates into a lower tier such as British voices. Browsers do not report a voice's gender, so this is best effort and varies by device.

## Decision path

1. The owner listens on the listening page and picks A, B, C or *None suitable* for each writer. Notes and choices can be copied back.
2. **For a chosen Qwen3 voice:** fix it through the reuse workflow, then confirm on three different passages that it stays the same voice.
3. **For a chosen Maya1 voice:** run the same three-passage consistency test. If the voice drifts, record the limitation.
4. **If no candidate meets the standard for a writer:** defer production audio for that writer. Keep the browser *Listen* feature, and revisit as open models improve.
