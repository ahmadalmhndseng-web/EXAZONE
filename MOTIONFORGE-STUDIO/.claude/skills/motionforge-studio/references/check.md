# The check before anything is sent

```bash
$MFS check P                       # the newest film of the project, whatever the style: preview or final
$MFS check P --video other.mp4     # another file, such as the one of style 26
```

Run it on every film before the person sees it, the preview and the final alike. It looks at the MP4 itself. It exists because the person had to
point out these faults themselves: words that did not match the voice, transitions that were not clean, music over the voice.
For styles 29 to 35 and 38 run `render.mjs <folder> info` first, so that the words are noted (style 36: `film.py <folder> info`; style 37 notes them by itself).

It prints `ok`, `WARN` or `FAIL` with the second, and lays every such moment out in `review/check/moments.jpg`: just before, then, just after. **Open that picture.**

| Line | What it means | What to do |
|---|---|---|
| voice in time | the recording in the film against the recording alone, every four seconds, to the end | `FAIL` over 120 ms: never send. Mix again, look for a cut that moved |
| words in time | a word stands more than 0.45 s before it is said, or comes 0.35 s after | put it on its word: `w(n,'word')`, or `mfs set`. Leave it only when the picture needs it early, and you looked |
| spelling | one letter apart from what is said | read both; correct the film, or the transcript if that was misheard |
| numbers | a price, phone number or year nobody said or gave | ask the person, or take it out |
| stand-in | «اسم المحل», 07xx… is still there | ask for the real one, or take it out |
| transitions | a picture that does not belong, a scrap of a shot, an empty moment | look at it. The planned flash of styles 17, 30 and 34 is fine |
| flashing | more than six changes of light in a second | take changes out; it can harm people |
| voice over music | music or effects as loud as the voice | lower them there |
| music, sound of transitions | the plain bed of the studio, or cuts without a sound | take both from the library (`references/templates.md`) |
| first two seconds | no words before 1.5 s | open with the headline |
| the drawing says | what the drawing tool could not place, such as words that would lie on the speaker | another place, another moment, fewer words |
| newest version | the film is older than its edit | draw it again |

Repair, draw again, check again. What stays has a reason you can say in a sentence: tell the person only what concerns them, in their words, not the list.
It does not replace looking: it cannot judge taste, the edge of the hair, or whether a picture fits the word. Those stay with you (section 5 of `SKILL.md`).
