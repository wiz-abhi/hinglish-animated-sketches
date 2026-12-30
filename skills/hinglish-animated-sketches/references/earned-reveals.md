# Earning a joke in the edit

A setup gives the audience a reasonable forecast. A punch changes the meaning of something already present. A tag makes the character live with that change. These can happen in a single gesture or over several connected sentences. A twist no one could predict because the crucial object first appeared at the reveal often feels arbitrary rather than surprising.

## Decide what to draw, leave out, or hold
- **Who is the audience wrong about?** An apparently helpful colleague could genuinely be helping, rather than secretly scheming. Consider giving the *same* ordinary action two honest interpretations. Show the action before stating either.
- **Who pays for courtesy?** List what each person owns, who physically carries it, and who actually benefits. A kindly action can cause trouble precisely because nobody intended it. A drawing should show the difference between handing someone a gift and handing them a delivery job.
- **When does the spectator become smarter than the speaker?** Give one physical clue a legible silhouette before the answer. A glance, label, ringtone or decoration that is essential to the joke must survive the chosen playback size and device. Never make a specific word in a subtitle the sole carrier of an action-based payoff.
- **Does the line do work the picture cannot?** Picture can show a rider opening a compartment. Speech might reveal why *he hoped it was locked*. Do not cut all narration. A long, self-justifying idea interrupted by another person's short practical reply is a different comic rhythm from a pile of scene labels.
- **Which body changes when the rule turns?** Someone who spent a scene handing things outward might hold the last object inward. In an ensemble, one person can react late while another has already changed course. Test the gesture at phone size; replacing a wide with the identical crowded wide plus zoom often just magnifies clutter.
- **After a cut, whose thing is it?** Carry both the *altered object* and its new owner into the next shot. A note/receipt, a new crease in clothing or a moved chair are useful only if the change survives the reverse. If the story is about a promise rather than an object, show which person now has to follow through.
- **Is it still a joke without the explanation?** For dialogue-first comedy the muted retelling may miss a pun. That is fine; it should still locate the conflict and changed relationship. Conversely, a narration-only read need not identify what is visually revealed. Judge each modality on what it was asked to carry.

### Two original independent exercises, not prebuilt episodes
1. Office copier: a novice spends a meeting trying not to look like he cannot operate it. Contrast the sentence he would say to his manager with what he would admit to a new joiner. Pick an incidental action that one misreads and the other recognizes. Reject the version in which somebody simply explains the machine for him.
2. Cricket umpire: a child invites her much taller grandfather to be neutral. How does he move his body when he realizes his own balcony plant is the unwritten boundary? Alternate endings must change who benefits, not just add different sarcastic closing lines. Mark whether the actual rule needs to be heard, seen, or both.

## A genuinely unspoiled script read, offline
One producer handles the files. Send the independent reader ONLY the contents of the current page; do not send the command, prompt, file path containing premise spoilers, source dialogue, shot plans, or both pages at once. Use a neutral filename. No online API, account, or installed video dependencies are required. Use a Python supporting this skill. The example uses an author-specified reveal anchor; the tool does not invent the joke or authenticate a human.

1. `python scripts/cold_read.py setup --script spoken.txt --before "एकदम सामने" --out blind/01.txt`  
   The exact excerpt must uniquely begin the withheld section. A missing or ambiguous excerpt is rejected. The reader sees neither the reveal nor the excerpt on page 1.
2. Record their actual answer before releasing the rest:  
   `python scripts/cold_read.py predict --script spoken.txt --before "एकदम सामने" --observer R1 --seen-ending no --goal "READER'S OWN ANSWER" --expect "READER'S OWN GUESS" --out producer/prediction.json`  
   A reader already briefed on the ending is **informed**, not blind. Use `yes` or `unknown` if appropriate. Do not invent any reader.
3. `python scripts/cold_read.py reveal --script spoken.txt --before "एकदम सामने" --prediction producer/prediction.json --out blind/02.txt` exposes page 2 only after the matching prediction has been recorded. If you rewrite the draft or move the withholding point, produce a new packet.
4. `python scripts/cold_read.py compare --script spoken.txt --prediction producer/prediction.json --observer R1 --retell "WHO CAUSED WHAT" --earlier-detail "WHAT MADE IT POSSIBLE" --friction "WHERE I LOST IT" --response "WHAT ACTUALLY FELT FUNNY, IF ANYTHING" --out producer/result.json`

Files cannot silently overwrite an earlier reader result. Commonsense revision options: if the reader can retell the change but saw it coming early, withhold one clue or change the cost; if *surprised but confused*, bring the clue forward or enlarge it; if *clear but not amusing*, pick a different character choice or payoff rather than adding pauses or louder sound effects. Protect a user-supplied script from silent rewriting: attempt a picture or performance fix first. This packet tests the spoken page; it does not replace voice audition, mute picture review, or a fresh viewing of the full export.
