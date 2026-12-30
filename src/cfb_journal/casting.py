"""Voice casting auditions for the six Journal personalities (experimental; owner decides the cast).

    python -m cfb_journal.casting audition ENGINE PERSONA OUT_DIR   synthesize one audition (maya1, qwen3, parler)
    python -m cfb_journal.casting roster OUT_DIR                    Kokoro's American male voices, one identical line
    python -m cfb_journal.casting analyze WAV TEXT                  duration, median pitch, transcript accuracy
    python -m cfb_journal.casting page AUDITION_DIR OUT.html [--embed]   owner listening page

Every voice is designed from a written description (research/journal/audio/casting/auditions.json) or is a model's
own stock voice. No reference recording of any person is used, so no voice is cloned or imitated. The models are
open-weight and licensed for commercial use (see docs/journal/VOICE-CASTING.md). Synthesis runs only in the
dispatch-only workflow journal-audio-sample.yml on the free hosted runner, never in production.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

from .narration import spoken

ROOT = Path(__file__).resolve().parents[2]
AUDITIONS = ROOT / "research/journal/audio/casting/auditions.json"
ENGINES = {
    "maya1": {"model": "maya-research/maya1", "license": "Apache-2.0", "params": "3B"},
    "qwen3": {"model": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "license": "Apache-2.0", "params": "1.7B"},
    "parler": {"model": "parler-tts/parler-tts-large-v1", "license": "Apache-2.0", "params": "2.2B"},
    "kokoro": {"model": "hexgrad/Kokoro-82M", "license": "Apache-2.0", "params": "82M"},
}
KOKORO_AMERICAN_MEN = ["am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck",
                       "am_santa"]
ROSTER_LINE = ("On September 26, 1936, a Texas Tech student named George Tate pulled on a mask and a scarlet cape, "
               "climbed onto a borrowed palomino, and rode onto the field ahead of the football team.")
PERSONA_NAMES = {"old_sportswriter": "The Old Sportswriter", "chronicler": "The Chronicler", "bard": "The Bard",
                 "folklorist": "The Folklorist", "strategist": "The Strategist", "investigator": "The Investigator"}


def auditions():
    return json.loads(AUDITIONS.read_text())["personas"]


def sentences(text, limit):
    """Group sentences into chunks of at most `limit` words, for models trained on short clips."""
    parts = re.split(r"(?<=[.!?:])\s+", text.strip())
    chunks, cur = [], []
    for s in parts:
        if cur and len(" ".join(cur + [s]).split()) > limit:
            chunks.append(" ".join(cur))
            cur = []
        cur.append(s)
    if cur:
        chunks.append(" ".join(cur))
    return chunks


# --- engines -------------------------------------------------------------------------------------------------
def _maya1(description, text, seed):
    import torch
    from snac import SNAC
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(seed)
    tok = AutoTokenizer.from_pretrained("maya-research/maya1")
    model = AutoModelForCausalLM.from_pretrained("maya-research/maya1", torch_dtype=torch.bfloat16).eval()
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    SOH, EOH, SOA, SOS, EOT, CODE_END, OFFSET = 128259, 128260, 128261, 128257, 128009, 128258, 128266
    prompt = (tok.decode([SOH]) + tok.bos_token + f'<description="{description}"> {text}' + tok.decode([EOT])
              + tok.decode([EOH]) + tok.decode([SOA]) + tok.decode([SOS]))
    ids = tok(prompt, return_tensors="pt", add_special_tokens=False)
    budget = int(len(text.split()) / 1.6 * 84) + 600  # generous: about 1.6 words a second at 84 codes a second
    with torch.inference_mode():
        out = model.generate(**ids, max_new_tokens=budget, temperature=0.4, top_p=0.9, repetition_penalty=1.1,
                             do_sample=True, eos_token_id=CODE_END)
    codes = [t for t in out[0, ids["input_ids"].shape[1]:].tolist() if OFFSET <= t <= 156937]
    frames = len(codes) // 7
    l1, l2, l3 = [], [], []
    for i in range(frames):
        s = [(c - OFFSET) % 4096 for c in codes[i * 7:(i + 1) * 7]]
        l1.append(s[0])
        l2 += [s[1], s[4]]
        l3 += [s[2], s[3], s[5], s[6]]
    with torch.inference_mode():
        z = snac.quantizer.from_codes([torch.tensor(level, dtype=torch.long).unsqueeze(0) for level in (l1, l2, l3)])
        audio = snac.decoder(z)[0, 0].float().numpy()
    return audio[2048:], 24000, {"codes": len(codes), "budget": budget}


def _qwen3(description, text, seed):
    import torch
    from qwen_tts import Qwen3TTSModel

    torch.manual_seed(seed)
    model = Qwen3TTSModel.from_pretrained(ENGINES["qwen3"]["model"], device_map="cpu", dtype=torch.float32)
    wavs, sr = model.generate_voice_design(text=text, language="English", instruct=description)
    return wavs[0], sr, {}


def _parler(description, text, seed):
    import numpy as np
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer

    name = ENGINES["parler"]["model"]
    model = ParlerTTSForConditionalGeneration.from_pretrained(name, attn_implementation="eager").eval()
    tok = AutoTokenizer.from_pretrained(name)
    sr = model.config.sampling_rate
    desc = tok(description, return_tensors="pt")
    pieces = []
    chunks = sentences(text, 32)  # the model was trained on clips of up to about 30 seconds
    for chunk in chunks:
        torch.manual_seed(seed)  # the same seed for every chunk keeps the designed voice as steady as the model allows
        prompt = tok(chunk, return_tensors="pt")
        with torch.inference_mode():
            gen = model.generate(input_ids=desc.input_ids, attention_mask=desc.attention_mask,
                                 prompt_input_ids=prompt.input_ids, prompt_attention_mask=prompt.attention_mask)
        wave = gen.cpu().float().numpy().squeeze()
        print(f"parler chunk: {wave.size} samples, peak {np.nanmax(np.abs(wave)) if wave.size else 0}, "
              f"nan {int(np.isnan(wave).sum())}", flush=True)
        pieces += [np.nan_to_num(wave), np.zeros(int(sr * 0.3), dtype="float32")]
    return np.concatenate(pieces), sr, {"chunks": len(chunks)}


RUN = {"maya1": _maya1, "qwen3": _qwen3, "parler": _parler}


# --- analysis ------------------------------------------------------------------------------------------------
def _words(text):
    return re.sub(r"[^a-z0-9' ]", " ", text.lower().replace("-", " ")).split()


def wer(reference, hypothesis):
    ref, hyp = _words(reference), _words(hypothesis)
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return round(prev[-1] / max(1, len(ref)), 3)


def analyze(path, text, whisper_model=None):
    """Objective checks only: they cannot judge age, accent or character, which need the owner's ear."""
    import librosa
    import numpy as np

    y, sr = librosa.load(path, sr=16000)
    f0, voiced, _ = librosa.pyin(y, fmin=50, fmax=300, sr=sr)
    f0 = f0[voiced] if voiced is not None else np.array([])
    result = {"seconds": round(len(y) / sr, 1),
              "median_pitch_hz": round(float(np.nanmedian(f0)), 1) if f0.size else None,
              "pitch_range_semitones": round(float(12 * np.log2(np.nanpercentile(f0, 95) / np.nanpercentile(f0, 5))), 1)
              if f0.size else None}
    if whisper_model is not None:
        heard = whisper_model.transcribe(path, language="en", fp16=False)["text"].strip()
        result.update(transcript=heard, word_error_rate=wer(spoken(text), heard))
    result["words_per_minute"] = round(len(text.split()) / max(1e-6, result["seconds"]) * 60)
    return result


def _whisper():
    try:
        import whisper
        return whisper.load_model("base.en")
    except Exception:  # analysis is optional; the auditions stand without it
        return None


def _write(path, audio, sr):
    import numpy as np
    import soundfile as sf

    audio = np.asarray(audio, dtype="float32")
    if not np.isfinite(audio).all() or not np.abs(audio).max() > 1e-4:
        raise RuntimeError("synthesis produced silence or invalid samples")
    peak = float(np.max(np.abs(audio)))
    sf.write(path, audio / peak * 0.89, sr)  # normalized to about -1 dBFS so auditions compare at equal loudness


def audition(engine, persona, out_dir, takes=2):
    """Synthesize up to `takes` takes and keep the most intelligible one (lowest transcript error)."""
    spec = auditions()[persona]
    passage = spec["passage"]
    if os.environ.get("CASTING_SMOKE"):  # a one-sentence check that every engine installs and speaks
        passage, takes = sentences(passage, 12)[0], 1
    text = spoken(passage)
    description = spec.get(engine, spec["description"])
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    whisper_model = _whisper()
    best = None
    for take in range(takes):
        seed = 1936 + take
        start = time.time()
        audio, sr, info = RUN[engine](description, text, seed)
        elapsed = time.time() - start
        wav = out / f"{persona}--{engine}--take{take + 1}.wav"
        _write(wav, audio, sr)
        stats = analyze(str(wav), passage, whisper_model)
        record = {"persona": persona, "engine": engine, **ENGINES[engine], "description": description, "seed": seed,
                  "take": take + 1, "generation_seconds": round(elapsed, 1),
                  "real_time_factor": round(elapsed / max(0.1, stats["seconds"]), 1), **info, **stats}
        print("TAKE\t" + json.dumps(record), flush=True)
        if best is None or record.get("word_error_rate", 1) < best[0].get("word_error_rate", 1):
            best = (record, wav)
        if record.get("word_error_rate", 1) <= 0.05:
            break
    record, wav = best
    final = out / f"{persona}--{engine}.wav"
    wav.rename(final)
    record["file"] = final.name
    record["sha256"] = hashlib.sha256(final.read_bytes()).hexdigest()
    (out / f"{persona}--{engine}.json").write_text(json.dumps(record, indent=1))
    return record


def roster(out_dir):
    """Kokoro re-evaluation: every American male stock voice reading one identical line, at natural speed."""
    from kokoro import KPipeline

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pipe = KPipeline(lang_code="a")
    whisper_model = _whisper()
    records = []
    for voice in KOKORO_AMERICAN_MEN:
        import numpy as np
        start = time.time()
        audio = np.concatenate([a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(ROSTER_LINE, voice=voice)])
        path = out / f"kokoro-{voice}.wav"
        _write(path, audio, 24000)
        rec = {"engine": "kokoro", "voice": voice, "file": path.name, "generation_seconds": round(time.time() - start, 1),
               **analyze(str(path), ROSTER_LINE, whisper_model)}
        print("ROSTER\t" + json.dumps(rec), flush=True)
        records.append(rec)
    (out / "kokoro-roster.json").write_text(json.dumps(records, indent=1))
    return records


# --- owner listening page ------------------------------------------------------------------------------------
def page(audition_dir, embed=False):
    """A self-contained listening page. Auditions are labelled A, B and C in an order that differs by personality,
    so the owner can listen before seeing which model made which voice."""
    root = Path(audition_dir)
    specs = auditions()
    css = ("body{font:16px/1.55 Georgia,serif;margin:0;background:#f7f4ec;color:#1b2433}"
           "header{background:#0f2340;color:#fff;padding:22px 18px;border-bottom:4px solid #c9a227}"
           "header h1{margin:0;font-size:1.5rem}header p{margin:.4rem 0 0;color:#dfe5ee;font:14px system-ui}"
           "main{max-width:820px;margin:0 auto;padding:12px 16px 60px}"
           "section{background:#fff;border:1px solid #e2dccb;border-radius:10px;padding:16px;margin:18px 0}"
           "h2{margin:.1rem 0 .3rem;color:#0f2340}.brief{font:14px system-ui;color:#4a5466}"
           "details.text{font-size:.95rem;margin:.6rem 0}.cand{border-top:1px solid #eee;padding:12px 0}"
           ".cand h3{margin:0 0 .4rem;font:600 15px system-ui}audio{width:100%}"
           ".pick{font:14px system-ui;display:flex;gap:14px;flex-wrap:wrap;margin-top:.5rem}"
           "details.meta{font:13px system-ui;color:#4a5466;margin-top:.4rem}textarea{width:100%;min-height:54px;font:14px system-ui}"
           "button{font:600 14px system-ui;background:#0f2340;color:#fff;border:0;border-radius:6px;padding:10px 14px}"
           ".note{font:13px system-ui;color:#4a5466}.roster audio{margin:.2rem 0 .6rem}")
    body = []
    for n, (persona, spec) in enumerate(specs.items()):
        engines = ["maya1", "qwen3", "parler"]
        engines = engines[n % 3:] + engines[:n % 3]
        cands = []
        for letter, engine in zip("ABC", engines):
            meta_path = root / f"{persona}--{engine}.json"
            mp3 = root / f"{persona}--{engine}.mp3"
            if not meta_path.exists() or not mp3.exists():
                cands.append(f'<div class="cand"><h3>Audition {letter}</h3><p class="note">Not produced: '
                             f'{html.escape(engine)} did not complete for this personality.</p></div>')
                continue
            meta = json.loads(meta_path.read_text())
            src = ("data:audio/mpeg;base64," + base64.b64encode(mp3.read_bytes()).decode()) if embed else mp3.name
            facts = (f"{ENGINES[engine]['model']} ({ENGINES[engine]['license']}), {meta['seconds']} s, "
                     f"median pitch {meta.get('median_pitch_hz')} Hz, transcript error "
                     f"{meta.get('word_error_rate', 'n/a')}, {meta.get('words_per_minute')} words a minute, "
                     f"generated in {meta['generation_seconds']} s on a free CPU runner")
            label = f"{PERSONA_NAMES[persona]}, audition {letter}"
            cands.append(
                f'<div class="cand"><h3>Audition {letter}</h3><audio controls preload="none" src="{src}" '
                f'aria-label="{html.escape(label)}"></audio>'
                f'<details class="meta"><summary>Reveal how this voice was made</summary>{html.escape(facts)}'
                f'<br>Voice description given to the model: <em>{html.escape(meta["description"])}</em></details></div>')
        picks = "".join(f'<label><input type="radio" name="pick-{persona}" value="{v}"> {v}</label>'
                        for v in ["A", "B", "C", "None suitable"])
        body.append(
            f'<section id="{persona}"><h2>{PERSONA_NAMES[persona]}</h2><p class="brief">{html.escape(spec["profile"])}</p>'
            f'<details class="text"><summary>The passage all three read (from the Journal article '
            f'"{html.escape(spec["source_article"])}")</summary><p>{html.escape(spec["passage"])}</p></details>'
            + "".join(cands)
            + f'<div class="pick" role="radiogroup" aria-label="Choice for {PERSONA_NAMES[persona]}">{picks}</div>'
            f'<textarea data-notes="{persona}" aria-label="Notes on {PERSONA_NAMES[persona]}" '
            f'placeholder="Notes (optional)"></textarea></section>')
    roster_path = root / "kokoro-roster.json"
    if roster_path.exists():
        rows = []
        for rec in json.loads(roster_path.read_text()):
            mp3 = root / rec["file"].replace(".wav", ".mp3")
            if mp3.exists():
                src = ("data:audio/mpeg;base64," + base64.b64encode(mp3.read_bytes()).decode()) if embed else mp3.name
                rows.append(f'<div>{html.escape(rec["voice"])} (median pitch {rec.get("median_pitch_hz")} Hz)'
                            f'<audio controls preload="none" src="{src}"></audio></div>')
        body.append('<section class="roster" id="kokoro"><h2>Re-evaluation: Kokoro\'s American men</h2><p class="brief">'
                    'The previous sample\'s model. All nine of its American male stock voices read the same line. '
                    'For reference only, not a casting candidate unless you hear otherwise.</p>' + "".join(rows) + "</section>")
    script = ("const K='cfj-casting-v1';const s=JSON.parse(localStorage.getItem(K)||'{}');"
              "document.querySelectorAll('input[type=radio]').forEach(r=>{if(s[r.name]===r.value)r.checked=true;"
              "r.addEventListener('change',()=>{s[r.name]=r.value;localStorage.setItem(K,JSON.stringify(s))})});"
              "document.querySelectorAll('textarea').forEach(t=>{t.value=s['n-'+t.dataset.notes]||'';"
              "t.addEventListener('input',()=>{s['n-'+t.dataset.notes]=t.value;localStorage.setItem(K,JSON.stringify(s))})});"
              "document.querySelectorAll('audio').forEach(a=>a.addEventListener('play',()=>document.querySelectorAll('audio')"
              ".forEach(b=>{if(b!==a)b.pause()})));"
              "document.getElementById('copy').addEventListener('click',()=>{const out=[...document.querySelectorAll('section[id]')]"
              ".filter(x=>x.id!=='kokoro').map(x=>x.querySelector('h2').textContent+': '+(s['pick-'+x.id]||'no choice')"
              "+(s['n-'+x.id]?' ('+s['n-'+x.id]+')':'')).join('\\n');navigator.clipboard.writeText(out).then(()=>"
              "{document.getElementById('copied').textContent='Copied.'},()=>{prompt('Copy your choices:',out)})});")
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,"
            "initial-scale=1\"><meta name=\"robots\" content=\"noindex,nofollow\"><title>Journal voice casting: owner auditions"
            f"</title><style>{css}</style></head><body><header><h1>Journal voice casting</h1><p>Owner auditions · "
            "experimental · not published. Three designed voices per personality read the same passage. Every voice is "
            "synthetic, designed from a written description; none is cloned from or imitates a real person.</p></header>"
            "<main><p class=\"note\">Listen, choose one audition or \"None suitable\" for each personality, and add notes. "
            "Choices are saved in this browser only. When finished, copy them and send them back.</p>"
            + "".join(body)
            + "<p><button id=\"copy\" type=\"button\">Copy my choices</button> <span id=\"copied\" class=\"note\" "
            f"aria-live=\"polite\"></span></p></main><script>{script}</script></body></html>")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["audition"]:
        print(json.dumps(audition(args[1], args[2], args[3])))
    elif args[:1] == ["roster"]:
        roster(args[1])
    elif args[:1] == ["analyze"]:
        print(json.dumps(analyze(args[1], args[2], _whisper())))
    elif args[:1] == ["page"]:
        Path(args[2]).write_text(page(args[1], embed="--embed" in args))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
