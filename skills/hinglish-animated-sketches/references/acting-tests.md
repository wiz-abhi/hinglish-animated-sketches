# Reusable acting tests

## Movement

A stride is the distance between two contacts by the same foot. Compute horizontal position first. Use cumulative path length, excluding camera movement. When an actor reverses direction, finish the previous step and start a fresh segment. Key an anticipation, an acceleration, a crossing and a stop. Keep the head readable at peak speed. In the studied School episode at 4:57–5:01 the runner's face stays easy to follow despite the large leg swings, then the next angle carries the action.

```python
from body import STRIDE, body, bob
from heads import head

def draw_run(canvas, start_x, floor_y, facing, scale, progress, settle):
    # progress, settle are in [0,1]. Ease progress only once, before this call.
    distance = 2 * STRIDE["run"] * progress
    x = start_x + facing * scale * distance
    lift = bob("run", distance) * (1 - settle)
    canvas.save()
    canvas.translate(x, floor_y - scale * (385 + lift))
    canvas.scale(facing * scale, scale)
    body(canvas, False, "run", travel=distance, settle=settle)
    head(canvas, False, "panic", .35, False, 1)
    canvas.restore()
```

Use facing +1 for motion right and -1 left. A walk works identically with "walk" in all three calls. The stride lengths are 352 and 192 rig units. Blend settle from 1 to 0 on starting and from 0 to 1 near rest. Prefer stops at whole strides. Leave several frames at contact to absorb speed. During a run, avoid changing scale or switching feet mid-plant. Tie each footfall to the contact frame. Keep the perspective floor stable and check the trailing leg clears the ground.

Run `python scripts/stride_check.py` with skia-python installed. The test checks local shoe pivots during stance. It cannot detect incorrect camera paths, scene translations, bad settling or a missing frame. Inspect rendered contact, passing, flight and landing over two steps at playback speed. For a retimed film regenerate speech markers and inspect cuts again.

## Face and speech

Draw either a profile nose in the contour or an internal bridge and tip. Remove residual shadow triangles on the cheek. Verify in mirror view and when the mouth opens widely. Head accepts an optional last argument shape_hint. Use closed for visible lip closures, teeth for fricatives when appropriate, round for rounded vowels, wide for open stress. Default None follows the energy envelope. Mark cues by listening to the specific take. Energy alone cannot identify a phoneme.

## Hindi auditions on a Ryzen 7 5800H CPU

Keep role, text, perceived level and listening conditions comparable. Test an excuse, an immediate question and an embarrassed answer. Check code switching, questioning melody, the quiet answer and character continuity. Record a peak emotion separately. Use fresh material for new scripts.

- Sound was preferred in one listening test. No model weights or voice IDs are included. With authorization reuse established voices. Never switch a single role mid-scene to patch words.
- [Hima Nano Hindi ONNX](https://huggingface.co/Prahaladha/hima-tts-nano-hi-ONNX) int8 ran locally. Ishaan and Meera with seed 144 were the most conversational local pair in this test. The model card lists a custom/other license. Verify terms before channel use. Its say method splits at sentences, so audit the result for acoustic resets.
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) with kokoro-onnx 0.6.1, Hindi lang hi and the v1.0 int8 model ran locally. hm_psi and hf_beta sounded clearer but stiffer here. Also tested hm_omega and hf_alpha. The voice table notes limited Hindi training. Compare a new script before deciding.
- [Indic Parler](https://huggingface.co/ai4bharat/indic-parler-tts) supports descriptions and named Hindi speakers. Audition Rohit and Divya if model access is available. [Chatterbox Multilingual](https://github.com/resemble-ai/chatterbox) lists Hindi. These were research candidates only. Never claim performance based on a model card.

Use original or authorized voices. For a quick local test use the model's published installation instructions in an isolated environment and supply complete conversational turns. Avoid downloading weights into the skill. Keep the selected master and compare the entire reply after every change.

## Optional future voice experiments

Only run a provider comparison when requested. ElevenLabs v3 and Chatterbox Multilingual are untested options here. If an original acted recording and an authorized target voice are available, try speech-to-speech conversion on a copy. Compare the timing of a hesitation, the change of register and the last stressed syllable against the original and Sound at matched loudness. Keep the existing cast unless the new take improves the exchange and preserves identity. Never use a reference creator's voice as the target.
