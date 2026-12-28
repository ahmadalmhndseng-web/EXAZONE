# Raw footage of someone talking: clean the speech, best sentence first

The person wants this for **every** raw video, without being asked: silences out, repetition out, what is said in a professional order, and the film opens with a hook,
the best sentence of the speech. Do it after the transcript is corrected (a wrong word hides a repetition) and before the picture of the styles.

```bash
$MFS tidy P > plan.txt            # the proposal
$MFS tidy P --load plan.txt       # after you have read and changed it; prints what the film says now and its length
$MFS tidy P --off                 # back to the order it was filmed in
```

One line for each sentence, in the order of the film:

```
> s1 32.90-35.96 | هل تعرف شنو أكبر غلط قبل ما تشتري لابتوب؟   # hook
x s1 3.68-5.15 | اليوم راح نحكي عن   # said again right after
  s1 7.42-10.35 | اليوم راح نحكي عن [عن] اختيار اللابتوب
? s1 12.00-14.20 | عندنا أحسن سعر   # much like what follows: an earlier take?
```

`>` opens the film (one line only), `x` is left out, `?` is kept until you decide, `[brackets]` cut words out of a line. Move lines to change the order. To split a sentence, write the
line twice, each with its part of the words. Words cannot be added: only what was said is there.

## The proposal is a start: edit it like an editor

The tool finds what repeats word for word and guesses the hook from its words. It does not understand the speech, so read all of it, then decide:

1. **Every `?`**: the same thing said twice keeps the better take, usually the last and most complete one. Two examples, a list or a deliberate contrast are not repetition: take the `?` off.
   Look also for the same idea in other words further apart, which the tool does not see.
2. **The hook**: a question the viewer has asked themselves, a mistake they make, a surprising fact, a number or a clear benefit. It must be understood with nothing before it
   (no "this", "it", "so"), be short (about 2 to 5 seconds) and be kept by the rest of the film. The three best guesses are at the top of the plan; a better one may be in the middle of a longer sentence: split it off.
   If the first sentence as filmed is the best, leave it.
3. **The order**: hook, the problem or the idea, the points from strongest or in their natural steps, proof or offer, how to get in touch. A greeting goes out or after the hook. A story, steps
   and "first, second, third" keep their order. Move whole thoughts: a sentence that begins with "because", "and this" goes along with the one it leans on.
4. **The meaning stays theirs.** Never join halves of different sentences into something the speaker did not say, never drop a condition, a "not" or the terms of a price or offer. If a cut could change what is
   promised, leave it in and ask.
5. **Too long** for the wanted length: leave out the weakest points with `x`, not the end.

`# ... a voice without words` marks sound that was not recognised: look at the footage there, or say that you did not check it. `!!` after loading names a word at a join whose time
is a guess: leave it out, or move the join to another word.

## Then

* Tell the person in their language, briefly, in the same message as the styles: the hook, the order in one line each, what was taken out and why, the length before and after. They can change it with a word.
  You cannot hear the result: say so if a join is in doubt.
* If they want it as filmed, `--off`.
* It applies to every style and stays when the style is changed. Correcting the transcript afterwards moves words: run `tidy` again.
* `edit` cuts what silence is left to about 0.3 seconds, and to less in fast styles. Look at the joins in the preview: the framing changes there, so that a jump looks meant.
* Not for a voice recorded from a script (`--voice`), and not for clips without speech.
