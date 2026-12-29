# Six effects on a spoken word

They go on any edited film, in any style, and land on the word that is said. The studio finds the second, makes room around the
speaker's head, keeps clear of captions, puts what belongs behind the speaker behind them, and adds the sounds. All of it is drawn at the size of
the final, so also in 4K.

| They say | Kind | What it needs |
|---|---|---|
| "حلقة صور", "كاروسيل 3D", pictures turning around the speaker | `ring` | 4 to 10 pictures or clips (1 is the least) |
| "صور أبيض وأسود", prints beside the speaker | `prints` | 2 pictures, up to 4 |
| "شبكة صور", several pictures at once | `grid` | 3 to 5 pictures or clips; `--labels` for a word under each |
| "خريطة", a place is named | `map` | the name of the place |
| "بطاقة دليل", "تعليق زبون", a comment, a chat, a review, an article | `proof` | a real screenshot |
| "صورة داخل الكلمة" | `word` | one picture; without one it is marble in the colours of the style |

```bash
$MFS transcript P                                              # the words as they are said
$MFS effect P ring   --word "شغلنا" --pictures a.jpg b.jpg c.jpg d.mp4
$MFS effect P prints --word "البداية" --pictures old1.jpg old2.jpg
$MFS effect P grid   --word "منتجاتنا" --pictures 1.jpg 2.jpg 3.jpg 4.jpg 5.jpg --labels عطور ساعات حقائب
$MFS effect P map    --word "بغداد" --sub "العراق" --water river
$MFS effect P word   --word "وأحلامهم" --text "أحلامهم" --pictures sky.jpg
$MFS effect P proof  --word "الزبائن" --pictures chat.jpg --mark .10,.42,.80,.08 --hide .10,.02,.80,.08
$MFS effect P remove --id ring-1                               # with both halves and its sounds
```

`--nth 2` when the word is said more than once, `--at 12.4` for a second in place of a word, `--for 3` for its length, `--silent` without sounds.
`map`: `--look night|day|sand`, `--colour "#ffcc00"` for the pin, `--pictures map.png` for a map of their own.

`proof`: the screenshot comes down as a card, the speaker moves under it, and a highlighter runs over the line that counts, from right to left in Arabic.
`--mark x,y,width,height` in parts of the picture (0 to 1, from the top left corner), one area for each line, two or three at most; `--hide` the same way for what nobody should read. Open the picture, measure the lines, and look at the
frame afterwards: the marker covers the letters from top to bottom and not the line below. `--labels "رأي زبون"` puts a word over it.

* **A proof is real or it is not there.** Only a screenshot that the person sent, of something that was really written. Never write, change, translate or draw a comment, a rating or a number, and do not make one "as an example" for a film that goes out. Hide names, faces and numbers of customers unless the person says that the customer agreed.
* Cut the screenshot to the message first, so that it can be read on a telephone: two to five lines.
* **Pictures are the client's own**, or they sent them for this film. If none are here, ask for them; do not take strangers' photographs, and do not present a drawn picture as a real photograph.
* **A place must be true**: the name as it was said, its real country, `--water` only for what is really there. The land is drawn, not a survey: never call it the exact map, and for an address use a real map picture they send.
* One effect at a time, three or four in a minute. Each needs a reason: a list of things (`grid`), memories (`prints`), a range of work (`ring`), a place (`map`), the strongest word (`word`).
* Do the effects last: `edit` builds the film again and drops them. The command says if other type is on screen at that moment; then take one of the two away.
* If the speaker walks or leans a lot, look at the whole stretch, not one frame. Afterwards: `$MFS preview P`, look at `frames.jpg`, show it, wait.
