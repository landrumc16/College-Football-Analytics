# Journal voice production: results (2026-12-30)

**Status.** All six full-article recordings in the owner-selected voices are complete and await the owner's evaluation.
Nothing is published, scheduled or paid for. No one on the development side can listen to audio: the figures here are
measurements, and audible acceptance is the owner's.

## Recordings

| Writer | Article | Length | Similarity to his audition | Closest other cast voice | Pace (audition) |
|---|---|---|---|---|---|
| Old Sportswriter (A, Maya1) | A Doorstop From California | 3:53 | 0.96 | 0.86 | 144 (154) |
| Chronicler (C, Maya1) | Twelve Points Down in Pasadena | 1:47 | 0.93 | 0.84 | 150 (153) |
| Bard (A, Qwen3) | Written in a Hotel Room | 2:20 | 0.95 | 0.49 | 145 (128) |
| Folklorist (A, Maya1) | The Rider Before the Rider | 3:01 | 0.92 | 0.86 | 147 (157) |
| Strategist (C, Maya1) | The Pass Was Already Legal | 2:20 | 0.96 | 0.87 | 162 (168) |
| Investigator (C, Qwen3) | What the Needle Recorded | 3:11 | 0.95 | 0.62 | 151 (141) |

Similarity is ECAPA speaker similarity (1.0 is identical). The Bard was compared only with the five other Qwen3
alternate-accent auditions. Pace is words a minute over the whole recording, pauses included. Receipts for every passage
are in `research/journal/audio/production/`.

## How a voice is held

- **Maya1** has no fixed voices. Each passage continues from the same 6.5-13 second excerpt of the selected audition.
  - The description alone drifted: the Folklorist scored 0.75, below another writer's audition (0.84).
  - Continuing from the whole 40-second audition garbled the ends of passages.
- **Qwen3** uses its documented design-then-reuse route, with the audition as the voice prompt for the Base model.
- **Across sessions:** each recording was made in a different session from its audition, on whichever processor the runner
  had. Two separate recordings of the same article were not compared.
- **Joins:** loudness differs by at most 0.5 dB between neighbouring passages. Median pitch moves 0.4-1.1 semitones, at
  most 2.3 (Bard).

## Known limitations

1. **The Bard reads about 13% faster than his audition**, after shorter passages, longer pauses and up to three takes.
   A pitch-preserving slowed copy (0.88x) is on the review page.
2. **The four Maya1 voices are related.** Their auditions score 0.67-0.87 against each other. Each recording is closest to
   its own audition, but whether listeners tell them apart is for the ear.
3. **Pronunciation to check by ear:** "1:47 left" (Investigator, 0:33, transcribed as 0.47), "Knute" (Strategist, 0:37),
   "Cochems" (Strategist, 1:21). Dorais, Cochems and Cawthon are still unverified in the lexicon.
4. **Compression was not isolated.** Maya1 runs at 8-bit precision; the auditions ran at 16-bit. In the one comparison made,
   16-bit was not better, but that comparison used the anchoring method since dropped.
5. **Emotion was not measured.**

## Production economics

| | |
|---|---|
| Finished audio | 16.5 minutes, six articles |
| Successful article runs | 6.4 runner-hours: 41-84 minutes each, 64 on average |
| Failed article runs | 4 of 10, 4.9 runner-hours |
| Consistency experiments | 8 runs (one failed), 6.6 runner-hours |
| Total | about 18 runner-hours, about 5 hours elapsed |
| Takes | 112 for 66 passages. Bard 37 for 15; Old Sportswriter 17 for 14 |
| Computing per second of finished audio, retakes included | Maya1 15-20 s; Qwen3 24-29 s |
| Money | none |

- **Failures.** Every failure was a runner that stopped responding. Qwen3 used up to several more gigabytes of memory with
  each passage. The two Maya1 failures are not explained. After passages were bounded, saved as they finished and the process
  restarted every five passages, 4 of 4 article runs succeeded. That is too few to call the problem solved.
- **Storage.** About 2 MB an article as MP3 and 4 MB lossless. A daily article with both is about 180 MB a month; keeping
  only MP3s is about 60 MB.
- **Capacity.** One article a day needs about 32 runner-hours a month at zero cost, since standard runners are free for
  public repositories. Each recording holds one runner for about an hour, and runners are shared with the site build, polls,
  game-day and knowledge workflows. One recording at a time, started outside game windows, is a prudent ceiling: about 30 a
  month. The limits are owner review time and storage, not computing.
- **Efficiency.** Maya1 costs about a third of what the auditions did (15-20 s against 35-47 s of computing per second of
  audio, retakes included).

## Preservation

The private repository's `voice-archive` branch holds the selected auditions (lossless and MP3), the six recordings, the
auditions not selected (MP3), descriptions, seeds, settings, exact model revisions, the lexicon and checksums. A fresh copy
rebuilt all six original WAVs byte for byte without any workflow artifact. Reference excerpts are cut from the originals by
`voice_production.excerpt`; their texts are in the run logs.

**Public copies still exist.** The audition audio is in artifacts and job logs of runs 52667233807 and 52668435486, and the
earlier smoke-test and Kokoro runs also hold audio. Removing them needs the owner's approval.

**The workflow reads the private archive (2027-01-01).**
- The `voice-*` modes read the selected auditions from the private store's `voice-archive` branch by default
  (`reference_source: archive`), with the token the site build already uses for the private store.
- `scripts/voice_archive_refs.py` finds each recording by the file name in `operations/journal/voice-cast.json` and
  accepts it only if its sha256 matches, so a changed or missing recording stops the run.
- The similarity comparison is against the other five selected voices. The auditions not selected are archived as
  MP3 only.
- `mode: voice-archive-check` verifies all six recordings in the archive, with no model, no audio output and nothing
  uploaded.
- The artifact path stays available as `reference_source: artifacts` until the artifacts expire on 2027-03-30. After
  that, the archive is the only source, and the public audition runs can then be removed with the owner's approval.
Full recordings were only ever printed encrypted.

**Owner listening package (2027-01-01).** `mode: listening-package` builds the six full-length article recordings into one
accessible package and commits it to the private store's `listening-package` branch, never to this repository or a
workflow artifact. Each recording is accepted only if its sha256 matches its production receipt. The package holds an
MP3 and the lossless FLAC of each recording, a plain-text transcript of each, and an `index.html` with labelled players,
a table of the recordings, full transcripts and the synthetic-voice notice (`scripts/voice_listening_package.py`).
To listen, download the branch as a ZIP from the private repository and open `index.html`.

## Pronunciation in the Master Knowledge Library (finding, not built)

The Records Room already registers `person_alias`, `organization_alias`, `terminology_alias` and `venue` records. A
pronunciation fits as an alias carrying the spoken form, region, evidence source and a status (verified, variant,
unresolved). `operations/journal/pronunciation.json` would then be generated from filed records and stay the one file that
narration and the browser reader use. No second repository is needed.

## Making a recording

Dispatch `journal-audio-sample.yml` with `mode=voice-article` and `personas=["bard"]`. Output is encrypted to
`operations/journal/audio-review-public-key.pem`. **The matching private key exists only in the session that made it**, so
a new session must commit its own public key first.
