# The 12 styles

| No. | Name | العربي | Suits | Avoid when |
|---|---|---|---|---|
| 1 | `scene` | نص داخل المشهد | shop and product ads with a speaker, waist-up shot | tight close-up, or no speaker |
| 2 | `viral` | ريلز سريع | hooks, tips, fast talk | calm or formal brands |
| 3 | `product_ad` | إعلان منتج | offers, prices, discounts (`--badge "خصم 20%"`) | no offer to state |
| 4 | `neon_tech` | تقني نيون | gaming, electronics, apps | bright family brands |
| 5 | `luxury` | فاخر | perfume, gold, property | cheap-price messages |
| 6 | `cinematic` | سينمائي | stories, places, clips without speech | dense information |
| 7 | `minimal` | بسيط | quiet brands, fashion | noisy backgrounds |
| 8 | `corporate` | شركات | services, clinics, offices (`--name`, `--role`) | entertainment |
| 9 | `podcast` | بودكاست | interviews, long talk | product ads |
| 10 | `educational` | تعليمي | explanations, lists, numbers | mood pieces |
| 11 | `documentary` | وثائقي | reports, true stories | sales |
| 12 | `retro` | ريترو | cafes, food, fun content | medical, legal |

Recommend from what is said and seen: an offer with a price → 3, several models or sizes listed aloud → 1, advice → 2 or 10,
no speech → 6. With silent clips, cuts follow the beat of the music.

# Style 1, `scene`, in full

Words decide what happens on screen, so give it a brief file: `mfs edit P --style 1 --brief brief.json`.

```json
{
  "headline": "ماك بوك|برو وإير\nبأنسب|سعر",
  "keywords": ["كل|الموديلات", "كل|الألوان", "تفاصيل|أكثر"],
  "products": [{"asset": "photo1"}, {"asset": "photo2"}],
  "call": {"title": "زبون يتصل", "subtitle": "اسم المحل"},
  "cta": {"headline": "اسم المحل", "button": "تواصلوا ويانا", "handle": "العنوان أو الرقم"}
}
```

* `thin|HEAVY`: thin word above, heavy word below. First headline line goes behind the head, second on the chest.
  Use words that are really spoken; each enters on its own spoken word.
* `products` step out from behind the speaker when models or colours are mentioned. Real photos
  (`mfs add P a.png --as photo1`, transparent background is best) beat drawn laptops:
  `{"body": "#d9dce1", "screen": ["#2a5bd7", "#e9d5ff"]}`. Drawn ones are only for laptop shops, as a stand-in.
* A list of amounts said aloud (256GB, 512GB, 1TB) becomes a running number; a second list becomes pills.
  Write the amounts in the short form in the transcript first.
* `call` shows when contacting is mentioned; the neon name when the shop's name is said.
* It zooms up to 1.5 times. Footage under 1080 pixels wide turns soft: ask for the original from the phone, not a copy
  saved from social media.
