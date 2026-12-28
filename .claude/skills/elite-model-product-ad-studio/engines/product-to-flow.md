# Product photo → model prompt → motion prompt (Google Flow)

The user sends a product photo. Reply in Arabic, prompts in English, each prompt in its own code block, complete, with no brackets left to fill in. Two turns, in this order. Never send the motion prompt in the first turn: it depends on the picture the user picks.

## Turn 1: the model image
1. Look at the product photo. Note the shape, proportions, colours, material, cap, label, logo, real size, and how a person really uses it. If the photo is blurred, cropped or hides the label, ask for a better one.
2. Say in two or three lines what you saw and the idea for the model.
3. Send the image prompt (below), written for this product.
4. Send search keywords for reference videos, Arabic and English, and ask for a choice: the user uploads a reference, or it is made without one (G2).
5. Steps for Flow: upload the product photo as the reference, choose 9:16, paste, generate a few, send back the best.

### Image prompt: what it contains, in order
- "Use the uploaded product photo as the exact product reference", then the visible product lock.
- **The model:** an original adult aged 25 to 32, never a likeness of a celebrity. Beauty comes from specifics, not from the word "beautiful": face shape, eyes, brows, lips, hair, expression. Real skin with pores and fine hairs, no plastic smoothing. A woman unless the user or product says otherwise. Features and clothes suit the audience; for Iraq and the Gulf, elegant and modest unless told otherwise. If the user supplied a model photo, lock that person instead and invent nothing.
- **Hands and use:** which hand, which fingers, where they touch, label to camera and uncovered, true size against the hand.
- **Frame:** 9:16, waist-up or closer, face and product both sharp, empty space at the top or bottom for Arabic text added later in the edit.
- **Light, set, clothes:** colours taken from the product so it stays the strongest colour.
- **Avoid line:** extra or fused fingers, altered label, invented text, watermark, second product, floating product, over-smoothed skin.

Pose the model at the *start* of the coming action, so the picture can be a first frame.

## Turn 2: the motion
The user sends back the picture. Open it and compare it with the product photo: shape, cap, label, logo, colour, size, fingers, face. If something is wrong, say what and send a short correction prompt; do not animate a wrong product. When it is right, record both locks and send:

1. **Main shot:** model and product, from the picture as first frame.
2. **Product shot:** close-up from the real product photo as first frame, so the label stays true.
3. A third shot only if the length needs it.

### Motion prompt: rules
- The picture already shows the look. Describe movement, not appearance; call the person "the woman" or "the man".
- One main action and one camera move per clip.
- Time it in beats that fill the clip, such as 0-2 s, 2-5 s, 5-8 s. The last second is a calm hold, for the cut.
- Say how things move: weight, speed, how the fingers keep their grip, how hair, cloth, liquid and reflections follow.
- Small life: a breath, one blink, a slight smile. No big head turns, no hand crossing the label, no passing the product between hands.
- Product lock again: same shape, colour and size in every frame, label toward camera, logo unchanged.
- Sound: natural effects only, no speech, no music, no on-screen text. Voice, music and Arabic text are added in the edit.
- End with what to avoid: morphing, warped label, extra fingers, flicker, face change, sudden zoom, cuts inside the clip.

### By product
| Product | Model action | Product shot |
|---|---|---|
| Perfume | lifts it beside the cheek, one soft spray to the neck | light passing through glass, slow quarter orbit |
| Skin care, make-up | one fingertip touch on the cheek | texture drop or swatch, macro |
| Food, drink | lifts it, first taste, honest reaction | steam, pour or drops |
| Jewellery, watch | slow wrist or neck turn into the light | one highlight travelling over the metal |
| Clothes, bag | one step or half turn, fabric follows | stitching and texture, slow slide |
| Device | one clear use with one hand | light sweep along the edge |

Show only what the product really does. A result or effect needs the user's confirmation.

## Flow settings
Models, lengths and prices in Flow change often. Do not state them from memory; tell the user to choose the highest quality their account shows, 9:16, about 8 seconds, with the picture as the first frame. Name a model only after checking it.

## Then
The user uploads the clips. Check them against the locks (G4) and go on with the edit in `SKILL.md` step 7.
