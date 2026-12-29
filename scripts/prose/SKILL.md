---
name: prose
description: Write and appraise story prose for the vault. Use before writing or revising any scene, tale or narrative passage, and when a passage is said to read flat, rushed, choppy, listy or like AI. Points at weak sentences among their neighbours, and at rhythm, tempo and tension across paragraphs.
---

# Prose

Our stories fail in one particular way. A moment opens, then the next sentences step out of it and list what
happened: he did this, and did that, and did the other. Every sentence is correct and none of them needed anyone in
particular to be there. This skill is for catching that, and for writing so that it doesn't happen.

## What we measured

We ran our drafts beside Brandon Sanderson's *Warbreaker* and eight older novels (Hardy, Dunsany, Mirrlees, MacDonald,
Grahame, George Eliot). Three things set the weak drafts apart:

- **The words were the likeliest ones.** 4.9 bits a token, against 5.3 to 5.6 for Sanderson and 5.4 to 6.4 for the
  older books. Fewer different words, too.
- **Three sentences in four began with who did it** (He, She, Hob, The clerk). In the books it is about half.
- **Things were joined with "and"**, where the books say what caused, stopped or spoiled what. Sanderson hardly ever
  puts two "and"s in one sentence.

Short sentences are not the fault. Sanderson's average twelve words. His work because somebody in them wants, doubts,
expects or is wrong about something.

## Start in the vault

A story grows out of what the vault already holds. If the notes round it are empty, fill those first, and
leave the story until they can carry it. Don't cover a gap with something made up on the spot.

1. **Read round the subject.** `lorewright refs`, `ties` and `around` on the place, the people and the age. Then the
   notes they lead to: the culture, the trade, the faith, who rules, what is feared there, what has happened there.
2. **Take people from the vault.** Is there somebody already written who could be in this story? If not, make them with
   `lorewright gen` from the town or faction. Names come from `.lorewright/names/`, never out of your head, and so do
   trades, customs and holdings from `.lorewright/lists/`. If the generator can't be run, say so and stop.
3. **Say what it means here.** One line, before drafting: what does this story show about Renascitur that couldn't be told
   of anywhere else? If it would work just as well in any old village, it isn't ours yet.
4. **Give no secret away.** What only the GM knows stays out, even from a hidden note.
5. **A stranger can follow it.** Feelings may go unsaid. What happened, to whom and why may not.

## Before writing

1. **Whose head?** Know what they want, what they're afraid of, what they are wrong about, and how they'd say it.
   Narration takes on their voice: "her great daft head", not "her head".
2. **What is the reader waiting to find out?** Hold it back. Open on the moment something happens and let the
   background come when it's needed.
3. **Which two or three moments matter?** Those get room: talk, objects, time passing, a thought that goes wrong.
   Everything between them gets a sentence or two. Never give every event the same helping.
4. **What does somebody decide, and who could argue with them?** That is a scene, with both of them in it. If the only
   real choice in the story is in a line of summary, the story is in the wrong places.
5. Check the facts against the vault, and that these people could really be in this room.

## Writing a sentence that couldn't be in any other story

- Give the action a mind. "He told page forty exactly what he thought of it", not "he wrote the correction down".
- Let one thing cause, stop or interrupt the next. If "and" could join them in any order, it's a list.
- Choose the detail only this person would notice, or only this trade would know.
- Let people talk, and let them not quite answer.
- Start where the interest is: "Three he had bled, because it was printed." Not every time, or that becomes the tic.
- **When it lands, stop.** Nothing hung on the end (", and went back for them twice"), and no clever remark on top. A
  riddle after a good beat kills the beat. Nor the reason why: show him write the name and stop, not "so that...".
- **Things can be hated, but they can't know.** A man can throw a book and call it names. It can't learn what it has
  done. And don't explain who he's really angry with: let the book's own words show what sort of man wrote it.
- **Nobody does a thing because the story needs it.** Ask what this person would really do with the pencil in their hand.
  A drover writes a warning, not a memorial; the dead ewe comes in as his proof.
- **Find the thing they'd do, and let it carry the feeling.** Nobody can list what they feel, and nobody would. A man who is
  angry with a false remedy crosses it out. Then stop at what he'd really do: he wouldn't rip an emperor's book, and no
  printer would keep the mistake in to show it crossed out.
- **Anything written or said is for somebody.** It holds only what that person could use. A note to a stranger can't name
  the ewe; let the reader, who has met her, hear it underneath.
- **An ending can't lean on something hurried past.** If the last line needs the reader to remember a thing, give that
  thing its own moment when it first comes, and say plainly at the end what is there.
- **Remember the way people remember:** what they saw, then what it cost them, and the facts only as they're needed.
  Nobody lies awake thinking of a page number.
- **Amounts belong to feelings.** People are vague about miles and years, and exact about what they love, fear, have
  lost or are proudest of. Today's count is clear for a week and then gone; an anniversary or a personal best stays for
  life. Would *this* person still know it by now? A shepherd knows how many ewes died and which they were. Any other exact fact draws the eye like a gun on the
  wall, so use it very rarely, and have it go off.
- An odd word has to be the exact one. Odd for its own sake is worse than plain.

## Appraising

```
python scripts/prose/appraise.py draft.md --surprise
python scripts/prose/appraise.py "docs/.../Note.md" --section "The first spring" --surprise
```

It lists every sentence with its length and opening, then says which are worth another look and why, going by the
sentences round them. Then it sets the whole passage beside the books. (`--surprise` needs
`pip install onnxruntime tokenizers numpy`. Leave it off if they can't be had. The tool needs Python 3.11 or later.)

**Tempo and tension** need a reader. Go through the finished draft as somebody who has never seen it, and write one
line for each paragraph in a scratch file:

```
mode | story time | tension 0-5 | what the reader is waiting to learn (blank if nothing)
scene | a minute | 3 | what does the emperor want?
summary | nineteen years | 2 | where is this going?
```

Modes are `scene`, `summary`, `inside` (a thought), `memory`, or whatever fits. Be honest: put down the question the
page raises, not the one that was meant. Then add `--map scratch.map` to see the curve. Look for:

- a scene of a few words between two summaries (a moment opened and dropped)
- summary after summary
- tension that never moves, or a middle with nothing left to wonder about
- a curve that only climbs. A story needs somewhere to breathe out before the end.

## Mending

1. Take each flag with the paragraph it's in and the ones either side. Ask what it's *for* there. Some are right:
   plain, likely words after a big moment can be the best thing on the page. Leave those.
2. Don't patch a listed run by splitting it or swapping a conjunction. Ask what the person was thinking as they did it,
   which of the actions matters, and cut the rest.
3. If a passage has more than a handful of flags, write it again from the person's side. Don't edit it line by line.
4. Read it aloud from the top. Anything you'd stumble over goes, whatever the numbers say.

When one line is turned down, don't patch the line. Read the whole story again for cause, timeline and motive: an ending
usually fails because of something missing near the start. After two failed drafts, get a reader who hasn't seen it.

**Never write to the numbers.** They say where to look. A passage can sit inside every range and be dull, and
the best paragraph in a story may be flagged twice.

The limits are in `rules.toml`. When a kind of sentence is caught that shouldn't be, or a new fault keeps turning up,
change the rule there.
