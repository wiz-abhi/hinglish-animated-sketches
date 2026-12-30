# Hindi speech on a CPU

For a private open-source TTS test, Piper produces separate turns with no dialogue history. It may flatten questions or struggle to whisper. For emotional range compare against an acted read.

## Prepare

Use Python 3.11 in an isolated environment. Run from the skill root with that environment activated. The first two commands need a connection. Synthesis runs locally. Replace ../project with the working project outside the installed skill.

```sh
python -m pip install piper-tts==1.9.3
python -m piper_tts.download_voices --download-dir ../project/models hi_IN-pratham-medium hi_IN-priyamvada-medium
python scripts/hindi_take.py ../project/dialogue.json ../project/takes --models ../project/models
```

Check [Hindi voice cards](https://huggingface.co/rhasspy/piper-voices/tree/main/hi/hi_IN) for the selected voice under medium/MODEL_CARD. Pratham and Priyamvada cards cite CC BY-NC-SA 4.0 training data. Optional rohan cites a separate IITM dataset license. Verify rights for your intended channel use independently of engine licensing.

## Write the spoken version

Pass UTF-8 JSON with one object per uninterrupted turn. Keep display spelling separately. Spell out numbers, pronounceable English loanwords and acronyms in Devanagari. Avoid stage directions, speaker names and punctuation after every emphasis. Try these probes before a full script.

```json
[
  {"voice":"pratham","text":"अरे ये गीला तौलिया मेरे बैग में किसने रखा?","speed":1},
  {"voice":"priyamvada","text":"तू ही तो कह रहा था कि सीट नहीं मिलती।","speed":1}
]
```

- Start at speed 1. Make a small change on a full retake for urgency or hesitation. The script uses length_scale = 1/speed at inference. It joins sentence phonemes before calling the acoustic model once per turn. Keep turns concise. For a long monologue, use a suitable long-form model or record it.
- Each WAV is peak-normalized to 0.8 and numbered in order. takes.json includes phoneme strings, text chunk count, duration, sample count and WAV digest. Output varies across runs. Give retakes a fresh folder, keep the chosen WAVs and match perceived loudness across voices in the final mix.
- Audition a question, reply and reveal in sequence at normal speed. In earlier tests a comma after मम्मी caused a conspicuous pause. बिल्कुल broke internally in one read while एकदम flowed. Treat these as examples. Change the phrase, then retake the whole turn. Never patch individual syllables or strip internal silence.
- Mix with timing based on the chosen audio, preserving room before answers to unheard questions. Check first and last consonants, particularly at joins. If the stress, accent or emotional switch still sounds wrong after two contrasting reads, audition another voice or ask for a performed take. Label the output as separate-turn TTS and disclose remaining issues.

## Optional question test

If a clear question is still flat after a full retake, audition a gentle pitch contour on the clean mono voice. Keep the original. This changes intonation only. It cannot repair unclear consonants, timing or a misread word.

```sh
python -m pip install praat-parselmouth
python scripts/pitch_read.py ../project/takes/01.wav ../project/question.wav low "[1,0,0,2]"
```

Choose low or high for the speaker's pitch register. Numbers are semitone offsets spaced evenly between first and last voiced samples. The helper also expands pitch variation slightly around the median using Praat overlap-add resynthesis. Use only on voiced speech. Reject buzzing, artificial rises or any loss of clarity. A yes/no question and an irritated demand need different delivery. A/B with the response attached.
