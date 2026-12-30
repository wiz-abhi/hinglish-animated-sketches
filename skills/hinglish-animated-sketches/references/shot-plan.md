# Shot plan schema

Use JSON when handing off a full video or multiple scenes to an animation renderer; a script-only or simple storyboard can use a table instead. All times are in seconds from the beginning of the output. Choose timings from actual voice/animatic when available, mark estimated duration otherwise.

Example:
```json
{
  "title": "Original sketch",
  "timing": "estimated",
  "duration": 8,
  "shots": [
    {"id":"s01","start":0,"end":3,"location":"kitchen","framing":"wide","action":"Child inspects a handwritten router label","cast":["child"],"continuity":"label on fridge","dialogue":[{"speaker":"child","text":"Is this the new password?"}]},
    {"id":"s02","start":3,"end":5,"location":"kitchen","framing":"medium","action":"Parent points to fridge","cast":["parent","child"],"continuity":"label unchanged","dialogue":[{"speaker":"parent","text":"Yes."}]},
    {"id":"s03","start":5,"end":8,"location":"kitchen","framing":"reaction close-up","action":"Child peers at the fridge screen","cast":["child"],"continuity":"same label, no moved props","dialogue":[]}
  ]
}
```

Run `python scripts/validate_shotplan.py path/to/plan.json` to check finite numeric timings, consecutive shots, duration, unique IDs, necessary fields and dialogue speaker/action constraints. Narrator or offscreen voices need not be in cast; use `"offscreen": true` for such dialogue entries. This structural check does not validate comedy, acting, factual claims, voices, copyright, or rendered timing; inspect an actual animatic and final output too.
