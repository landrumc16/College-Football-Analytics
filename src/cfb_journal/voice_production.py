"""Long-form narration in the owner-selected voices (operations/journal/voice-cast.json). Dispatch-only, never public.

    python -m cfb_journal.voice_production experiment PERSONA REFERENCE_DIR OUT_DIR   compare ways to hold a voice
    python -m cfb_journal.voice_production article PERSONA REFERENCE_DIR OUT_DIR      one complete article

Neither model has a named, fixed voice: the same description gives a new speaker on every call. Every passage here is
therefore conditioned on the selected audition itself, which is the Institute's own synthetic recording:
- Maya1 continues from a short excerpt of the audition (its text and audio codes), so new speech carries on in that
  voice. Each passage restarts from the same excerpt, never from the previous passage, so drift cannot accumulate.
  The excerpt is short because continuing from the full 40-second audition garbled the ends of passages (run 52760191648).
- Qwen3 uses its documented design-then-reuse route: the audition is the voice prompt for the Base model.
Maya1 runs in llama.cpp (converted from the same weights) because it is several times faster on a CPU.
"""
from __future__ import annotations

import gc
import hashlib
import json
import os
import re
import resource
import sys
import time
from pathlib import Path

from . import article as article_source
from .casting import ROOT, _words, auditions, sentences, wer
from .narration import spoken

CAST = json.loads((ROOT / "operations/journal/voice-cast.json").read_text())
SR = 24000
FRAME = 2048  # samples per SNAC frame; seven codes each
SOH, EOH, SOA, SOS, EOT, CODE_END, OFFSET = 128259, 128260, 128261, 128257, 128009, 128258, 128266
MAX_WORDS = 70
ANCHOR_SECONDS = 8
PASSAGES_PER_PROCESS = 5
CONTINUE = 75  # exit status: run the same command again for the remaining passages
CLOSING = "From the College Football Journal. This narration was made with a synthetic voice."


def passages(path, max_words=MAX_WORDS, pause_between_sentences=0.35, pause_between_paragraphs=0.75):
    """(spoken text, pause after in seconds) for the title, every paragraph and the closing disclosure."""
    meta = article_source.load(path)
    out = [(spoken(meta["title"]).rstrip(".") + ".", 1.0)]
    for para in article_source.paragraphs(meta["body"]):
        chunks = sentences(spoken(re.sub(r"\s+", " ", para)), max_words)
        out += [(c, pause_between_sentences) for c in chunks[:-1]] + [(chunks[-1], pause_between_paragraphs)]
    out[-1] = (out[-1][0], 1.2)
    # A few words alone are too short to hold a voice, so they are spoken together with the passage that follows.
    joined = []
    for text, pause in out:
        if joined and len(joined[-1][0].split()) < 12:
            joined[-1] = (joined[-1][0] + " " + text, pause)
        else:
            joined.append((text, pause))
    return joined + [(CLOSING, 0.0)]


# --- Maya1 ---------------------------------------------------------------------------------------------------
class Maya1:
    def __init__(self, persona, gguf, anchor):
        """`anchor` is (spoken text, audio) from the selected audition, or None to use the description alone."""
        import numpy as np
        import torch
        from llama_cpp import Llama
        from snac import SNAC
        from transformers import AutoTokenizer

        self.np, self.torch = np, torch
        self.tok = AutoTokenizer.from_pretrained("maya-research/maya1", revision=CAST["revisions"]["maya-research/maya1"])
        self.llm = Llama(model_path=gguf, n_ctx=8192, n_batch=512, n_threads=os.cpu_count(), verbose=False)
        self.snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
        self.description = CAST["cast"][persona]["description"]
        self.ref_text, self.ref_codes = "", []
        if anchor is None:
            return
        self.ref_text, wav = anchor
        with torch.inference_mode():
            levels = self.snac.encode(torch.from_numpy(wav)[None, None])
        a, b, c = (level[0].tolist() for level in levels)
        for i in range(len(a)):
            frame = [a[i], b[2 * i], c[4 * i], c[4 * i + 1], b[2 * i + 1], c[4 * i + 2], c[4 * i + 3]]
            self.ref_codes += [code + OFFSET + 4096 * slot for slot, code in enumerate(frame)]

    def speak(self, text, seed):
        import ctypes

        import llama_cpp

        np = self.np
        rng = np.random.default_rng(seed)
        tok = self.tok
        words = f"{self.ref_text} {text}".strip()
        prompt = (tok.decode([SOH]) + tok.bos_token + f'<description="{self.description}"> {words}' + tok.decode([EOT])
                  + tok.decode([EOH]) + tok.decode([SOA]) + tok.decode([SOS]))
        ids = tok(prompt, add_special_tokens=False)["input_ids"] + self.ref_codes
        self.llm.reset()
        self.llm.eval(ids)
        seen = np.zeros(OFFSET + 7 * 4096, dtype=bool)
        seen[[i for i in ids if i < len(seen)]] = True
        codes, budget = [], int(len(text.split()) / 1.5 * 84) + 500
        budget = min(budget, 8192 - len(ids) - 8)
        n_vocab = self.llm.n_vocab()
        while len(codes) < budget:
            slot = len(codes) % 7
            pointer = llama_cpp.llama_get_logits_ith(self.llm.ctx, -1)
            logits = np.ctypeslib.as_array(ctypes.cast(pointer, ctypes.POINTER(ctypes.c_float)), (n_vocab,))
            allowed = np.arange(OFFSET + slot * 4096, OFFSET + (slot + 1) * 4096)  # only codes valid at this slot
            if slot == 0 and len(codes) > 40:
                allowed = np.append(allowed, CODE_END)
            s = logits[allowed].astype("float64")
            # Same order and values as the audition: repetition penalty, temperature, top-k, top-p.
            s = np.where(seen[allowed], np.where(s > 0, s / 1.1, s * 1.1), s) / 0.4
            order = np.argsort(-s)[:50]
            p = np.exp(s[order] - s[order[0]])
            p /= p.sum()
            keep = np.cumsum(p) - p < 0.9
            token = int(allowed[rng.choice(order[keep], p=p[keep] / p[keep].sum())])
            if token == CODE_END:
                break
            codes.append(token)
            seen[token] = True
            self.llm.eval([token])
        return self.decode(codes), {"codes": len(codes), "hit_budget": len(codes) >= budget}

    def decode(self, codes):
        torch = self.torch
        # Decode after the audition's last frames so the codec starts warm, then drop them.
        warm = self.ref_codes[-7 * 4:]
        skip = len(warm) // 7 or 1  # without an anchor, drop one start-up frame, as the auditions did
        full = warm + codes[:len(codes) // 7 * 7]
        l1, l2, l3 = [], [], []
        for i in range(0, len(full), 7):
            s = [(c - OFFSET) % 4096 for c in full[i:i + 7]]
            l1.append(s[0])
            l2 += [s[1], s[4]]
            l3 += [s[2], s[3], s[5], s[6]]
        with torch.inference_mode():
            z = self.snac.quantizer.from_codes([torch.tensor(x)[None] for x in (l1, l2, l3)])
            return self.snac.decoder(z)[0, 0].float().numpy()[skip * FRAME:]


# --- Qwen3 ---------------------------------------------------------------------------------------------------
class Qwen3:
    def __init__(self, persona, reference, model):
        import torch
        from qwen_tts import Qwen3TTSModel

        self.torch = torch
        self.model = Qwen3TTSModel.from_pretrained(
            model, revision=CAST["revisions"].get(model), device_map="cpu", dtype=torch.float32)
        self.prompt = self.model.create_voice_clone_prompt(
            ref_audio=str(reference), ref_text=spoken(auditions()[persona]["passage"]))

    def speak(self, text, seed):
        self.torch.manual_seed(seed)
        # 12.5 frames a second. Without a limit, a take that never ends runs until the machine fails.
        budget = int((len(text.split()) / 1.3 + 4) * 12.5)
        wavs, sr = self.model.generate_voice_clone(text=text, language="English", voice_clone_prompt=self.prompt,
                                                   max_new_tokens=budget)
        assert sr == SR
        return wavs[0], {"hit_budget": len(wavs[0]) / SR * 12.5 >= budget - 2}


# --- measurement ---------------------------------------------------------------------------------------------
class Judge:
    """Objective checks: does it say the words, and is it the same speaker as the selected audition?"""

    def __init__(self, reference):
        import soundfile as sf
        import torch
        import whisper
        from speechbrain.inference.speaker import EncoderClassifier

        self.torch = torch
        self.asr = whisper.load_model("small.en")
        self.encoder = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb", savedir="/tmp/ecapa")
        wav, _ = sf.read(reference, dtype="float32")
        self.reference = self.embed(wav)
        third = len(wav) // 3
        parts = [self.embed(wav[i * third:(i + 1) * third]) for i in range(3)]
        self.self_similarity = [round(float(p @ self.reference), 3) for p in parts]  # the audition against itself

    def embed(self, wav):
        import librosa
        w = librosa.resample(wav, orig_sr=SR, target_sr=16000)
        with self.torch.inference_mode():
            e = self.encoder.encode_batch(self.torch.from_numpy(w)[None])[0, 0]
        return e / e.norm()

    def __call__(self, wav, text):
        import librosa
        import numpy as np
        w = librosa.resample(wav, orig_sr=SR, target_sr=16000)
        heard = self.asr.transcribe(w.astype("float32"), language="en", fp16=False, temperature=0.0)["text"].strip()
        f0, voiced, _ = librosa.pyin(w, fmin=50, fmax=300, sr=16000)
        f0 = f0[voiced]
        seconds = len(wav) / SR
        return {"seconds": round(seconds, 2), "word_error_rate": wer(text, heard), "transcript": heard,
                "voice_similarity": round(float(self.embed(wav) @ self.reference), 3),
                "median_pitch_hz": round(float(np.median(f0)), 1) if f0.size else None,
                "pitch_range_semitones": round(float(12 * np.log2(np.percentile(f0, 95) / np.percentile(f0, 5))), 1)
                if f0.size else None,
                "words_per_minute": round(len(text.split()) / seconds * 60)}


def excerpt(judge, reference, persona, target):
    """Whole consecutive sentences of the audition lasting about `target` seconds, cut in the pauses around them."""
    import difflib

    import numpy as np
    import soundfile as sf
    wav, _ = sf.read(reference, dtype="float32")
    heard = [w for seg in judge.asr.transcribe(str(reference), language="en", fp16=False, word_timestamps=True)["segments"]
             for w in seg["words"]]
    said = sentences(spoken(auditions()[persona]["passage"]), 1)
    tokens = [(t, n) for n, s in enumerate(said) for t in _words(s)]
    heard_tokens = [(t, k) for k, w in enumerate(heard) for t in _words(w["word"])]
    match = {}
    for a, b, size in difflib.SequenceMatcher(None, [t for t, _ in tokens], [t for t, _ in heard_tokens],
                                              autojunk=False).get_matching_blocks():
        match.update({a + i: heard_tokens[b + i][1] for i in range(size)})
    cuts = {0: 0, len(said): len(wav)}
    for n in range(1, len(said)):
        first = next(i for i, (_, s) in enumerate(tokens) if s == n)
        if first - 1 in match and first in match:  # both words beside the boundary were recognized
            lo, hi = int((heard[match[first - 1]]["end"] - 0.1) * SR), int((heard[match[first]]["start"] + 0.1) * SR)
            energy = [np.abs(wav[i:i + 960]).sum() for i in range(lo, max(lo + 1, hi - 960), 240)]
            cuts[n] = lo + 240 * int(np.argmin(energy)) + 480
    spans = [(a, b) for a in cuts for b in cuts if a < b and (cuts[b] - cuts[a]) / SR >= 5]
    a, b = min(spans, key=lambda s: abs((cuts[s[1]] - cuts[s[0]]) / SR - target))
    audio = wav[cuts[a]:cuts[b]]
    audio = audio[:len(audio) // FRAME * FRAME]
    text = " ".join(said[a:b])
    print("ANCHOR\t" + json.dumps({"seconds": round(len(audio) / SR, 1), "text": text}), flush=True)
    return text, audio


def tidy(wav):
    """Trim edge silence and match loudness, so passages join evenly."""
    import librosa
    import numpy as np
    _, (a, b) = librosa.effects.trim(wav, top_db=38)
    wav = np.array(wav[max(0, a - 960):b + 1920], dtype="float32")
    level = np.sqrt(np.mean(wav[np.abs(wav) > 0.01] ** 2)) if (np.abs(wav) > 0.01).any() else 0
    if level < 1e-3:
        raise RuntimeError("synthesis produced silence")
    wav *= 0.1 / level
    fade = np.linspace(0, 1, 240, dtype="float32")
    wav[:240] *= fade
    wav[-240:] *= fade[::-1]
    return wav


def checked_reference(persona, directory):
    ref = CAST["cast"][persona]["reference"]
    path = Path(directory) / ref["file"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["wav_sha256"]:
        raise SystemExit(f"{path} is not the recording the owner selected")
    return path


def revisions(names):
    from huggingface_hub import HfApi
    out = {}
    for name in names:
        info = HfApi().model_info(name)
        out[name] = {"revision": info.sha, "last_modified": str(info.last_modified),
                     "license": (info.card_data or {}).get("license"), "base_model": (info.card_data or {}).get("base_model")}
    return out


def memory(label):
    rows = dict(line.split(":") for line in Path("/proc/meminfo").read_text().splitlines())
    free, swap = (round(int(rows[k].split()[0]) / 1e6, 1) for k in ("MemAvailable", "SwapFree"))
    print(f"MEMORY\t{label}: {free} GB available, {swap} GB swap free", flush=True)


def take(voice, judge, text, seed):
    start = time.time()
    wav, info = voice.speak(text, seed)
    elapsed = time.time() - start
    wav = tidy(wav)
    record = {"seed": seed, "generation_seconds": round(elapsed, 1), **info, **judge(wav, text)}
    record["real_time_factor"] = round(elapsed / record["seconds"], 2)
    return wav, record


def peer_similarity(judge, embedding):
    """Similarity means something only next to what the other characters' auditions score."""
    import soundfile as sf
    return {path.stem: round(float(judge.embed(sf.read(path, dtype="float32")[0]) @ embedding), 3)
            for path in sorted(Path("peers").glob("*/*--*.wav")) if "--take" not in path.stem}


def experiment(persona, reference_dir, out_dir):
    import soundfile as sf
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    reference = checked_reference(persona, reference_dir)
    judge = Judge(reference)
    engine = CAST["cast"][persona]["engine"]
    texts = [t for t, _ in passages(ROOT / f"research/journal/articles/{CAST['cast'][persona]['article']}.md")]
    texts = [t for t in texts if len(t.split()) >= 35][1:4]
    if engine == "maya1":
        gguf = os.environ["MAYA_GGUF_DIR"] + "/q8_0.gguf"
        plans = [("description-only", lambda: Maya1(persona, gguf, None))]
        plans += [(f"anchor-{n}s", lambda n=n: Maya1(persona, gguf, excerpt(judge, reference, persona, n))) for n in (8, 16)]
        names = ["maya-research/maya1", "hubertsiuzdak/snac_24khz"]
    else:
        names = ["Qwen/Qwen3-TTS-12Hz-1.7B-Base", "Qwen/Qwen3-TTS-12Hz-0.6B-Base", "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"]
        plans = [(n.split("12Hz-")[1], lambda n=n: Qwen3(persona, reference, n)) for n in names[:2]]
    peers = peer_similarity(judge, judge.reference)
    print("PEERS\t" + json.dumps(peers), flush=True)
    results = {"persona": persona, "audition_self_similarity": judge.self_similarity, "models": revisions(names),
               "other_auditions": peers, "takes": []}
    for name, make in plans:
        voice = make()
        memory(name)
        for n, text in enumerate(texts):
            try:
                wav, rec = take(voice, judge, text, 100 + n)
            except Exception as error:  # one failed condition must not lose the others
                rec, wav = {"error": repr(error)}, None
            rec = {"condition": name, "passage": n, **rec}
            print("RESULT\t" + json.dumps(rec), flush=True)
            results["takes"].append(rec)
            if wav is not None:
                sf.write(out / f"{persona}--{name}--{n}.flac", wav, SR)
        del voice
        gc.collect()  # two 1.7B models at once exhaust the runner's memory
    (out / f"{persona}--experiment.json").write_text(json.dumps(results, indent=1))


def article(persona, reference_dir, out_dir, takes=3):
    import numpy as np
    import soundfile as sf
    began = time.time()
    out = Path(out_dir)
    parts = out.parent / "parts"  # finished passages, so an interrupted recording resumes
    for folder in (out, parts):
        folder.mkdir(parents=True, exist_ok=True)
    spec = CAST["cast"][persona]
    reference = checked_reference(persona, reference_dir)
    judge = Judge(reference)
    if spec["engine"] == "maya1":
        source = os.environ.get("MAYA_GGUF", "q8_0")
        anchor = excerpt(judge, reference, persona, ANCHOR_SECONDS)
        voice = Maya1(persona, f"{os.environ['MAYA_GGUF_DIR']}/{source}.gguf", anchor)
        names = ["maya-research/maya1", "hubertsiuzdak/snac_24khz"]
    else:
        source = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
        voice, names = Qwen3(persona, reference, source), [source]
    ready = time.time()
    memory("models loaded")
    # Other Maya1 characters score 0.67-0.87 against each other (run 52771230950), so the bar sits just below what the
    # audition's own thirds score.
    floor = min(judge.self_similarity) - 0.06
    path = ROOT / f"research/journal/articles/{spec['article']}.md"
    script = passages(path, **spec.get("narration", {}))
    todo = [n for n in range(len(script)) if not (parts / f"{n}.json").exists()]
    for n in todo[:PASSAGES_PER_PROCESS]:
        text, tried = script[n][0], []
        for attempt in range(takes):
            try:
                wav, rec = take(voice, judge, text, 1936 + 100 * n + attempt)
            except RuntimeError as error:
                print("FAILED\t" + repr(error), flush=True)
                continue
            # How far the pace strays from the audition the owner chose, beyond a natural 20 percent.
            pace = max(0, abs(np.log(rec["words_per_minute"] / spec["reference"]["words_per_minute"])) - 0.2)
            rec["pace_excess"] = round(float(pace), 3)
            score = rec["word_error_rate"] - rec["voice_similarity"] + pace + bool(rec.get("hit_budget"))
            tried.append((score, attempt, wav, rec))
            print("TAKE\t" + json.dumps({"passage": n, **rec}), flush=True)
            # Under six seconds a speaker measurement is unreliable, and one misheard word is a large rate.
            clear = rec["word_error_rate"] <= max(0.08, 1.5 / len(text.split()))
            if clear and pace == 0 and (rec["voice_similarity"] >= floor or rec["seconds"] < 6) and not rec.get("hit_budget"):
                break
        if not tried:
            raise SystemExit(f"passage {n} could not be synthesized")
        _, _, wav, rec = min(tried, key=lambda t: t[:2])
        np.save(parts / f"{n}.npy", wav)
        (parts / f"{n}.json").write_text(json.dumps({
            "passage": n, "text": text, "takes_used": len(tried),
            "all_generation_seconds": round(sum(t[3]["generation_seconds"] for t in tried), 1), **rec}))
        memory(f"passage {n} done")
    if len(todo) > PASSAGES_PER_PROCESS:
        return CONTINUE
    audio, records, clock = [], [], 0.0
    for n, (_, pause) in enumerate(script):
        wav = np.load(parts / f"{n}.npy")
        records.append({"starts_at": round(clock, 2), **json.loads((parts / f"{n}.json").read_text())})
        audio += [wav, np.zeros(int(pause * SR), dtype="float32")]
        clock += len(wav) / SR + pause
    full = np.concatenate(audio)
    full = full / np.abs(full).max() * 0.89
    target = out / f"{persona}--{spec['article']}.flac"
    sf.write(target, full, SR)
    generation = sum(r["all_generation_seconds"] for r in records)
    receipt = {"persona": persona, "article": spec["article"], "article_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "file": target.name, "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
               "seconds": round(len(full) / SR, 1), "synthesizer": source, "models": revisions(names),
               "audition_self_similarity": judge.self_similarity, "similarity_floor": round(floor, 3),
               "whole_recording_similarity": round(float(judge.embed(full) @ judge.reference), 3),
               "similarity_to_all_auditions": peer_similarity(judge, judge.embed(full)),
               "model_load_seconds": round(ready - began), "generation_seconds": round(generation),
               "real_time_factor": round(generation / (len(full) / SR), 2), "final_process_seconds": round(time.time() - began),
               "peak_memory_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1),
               "flac_bytes": target.stat().st_size, "passages": records}
    (out / f"{persona}--article.json").write_text(json.dumps(receipt, indent=1))
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 4 and args[0] in ("experiment", "article"):
        return {"experiment": experiment, "article": article}[args[0]](*args[1:]) or 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
