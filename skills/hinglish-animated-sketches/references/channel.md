# Character and scene direction

## Choose the situation

Look for a contradiction an audience can catch before the speaker does. Give the other character a practical reason to test the excuse. Let the first laugh happen when the accused has to give an embarrassingly honest answer. Save a second discovery for the ending.

For a fresh premise, write that honest answer first. Try removing the last line. Keep it only if it adds a discovery or a sharper laugh. Vary the relationship, stakes or person who gets the last laugh.

## Direct the actors

For the included Kabir rig try a youthful conversational Hindi voice. Let bravado collapse into a quiet admission when caught. For Meera, try a warm, matter-of-fact voice with a sharp call across the house and an understated payoff. Ask what each speaker wants from the other.

## Audition the argument

Listen to at least one excuse, a quick challenge and the embarrassed answer in sequence before committing to a voice. Listen again with the picture hidden. Can you tell who is winning? Can you hear the instant the same person switches from pushing back at home to politely asking a stranger for a favour? If each line is intelligible but nobody sounds affected by what was just said, redraft or perform again. Mechanical pitch rises alone failed to rescue the previous pilots.

For Sound, follow the available speech skill. Keep one speaker per recording, use the same authorized voice across the scene, and mark complete utterances in timed rows. Include room for breaths. In this pilot, detailed bracketed acting notes in every row coincided with changes of speaker within a role. A second take with a single consistent performance brief and plain spoken rows held character better. Check the actual beginning, middle and end of each stem. Log changed words and reject miscasts. Edit at thought boundaries, level the turns in context and keep sound effects off important consonants. Any counting or pauses must agree with what happens on screen.

## Stage a visible change

Establish a recognizable room, show full-body effort, isolate a detail at contact and cut to a consequence. Work with a restrained palette, directional eyes, clothing folds and textured light. Keep the source artwork private.

The original recurring cast can be drawn from Python 3.11 using skia-python 144.0 or later. Run this from a project with the skill's scripts directory on the import path.

```python
import skia
from body import body, phone_overlay
from heads import head
s = skia.Surface(420, 550)
c = s.getCanvas()
c.clear(0xfff8dfc1)
c.translate(180, 133)
body(c, False, 'stand', 0, (-62,20), None, 'phone')
head(c, False, 'pleading', .45, False, 1)
phone_overlay(c, False, (-62,20))
s.makeImageSnapshot().save('kabir.png', skia.kPNG)
```

Both modules use head centre as origin. Flip the whole canvas horizontally to face left. Pass True for Mum. Feet are 385 units down for stand/walk/run and 302 for crouch. For walking and running pass travel in local drawing units as in the [movement example](acting-tests.md). A free-running phase is for in-place tests only. Pass local coordinates for near and far hands. Props include point, palm, phone, money and box. Mouth opening ranges from 0 to 1. Supply blink and gaze separately. A pointing fingertip lies near hand plus (38, -10). Check the prop position and the listener's eyeline before, during and after the interaction. A single switch close-up can communicate more than five dialogue cuts. Inspect the running pose in motion and correct sliding. Avoid cutting to identical poses on every line.
