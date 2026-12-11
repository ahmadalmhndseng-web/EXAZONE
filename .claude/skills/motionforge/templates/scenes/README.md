# Scene kit (reuse instead of rewriting 300 lines per project)
Copy `scene-kit.js` into the project's `comp/` and load it before your timeline. Provides `MF.person`, `MF.swipe`, `MF.pulses`.
CSS needed for swipes: `.swipe{position:absolute;top:-200px;left:-400px;width:1900px;height:2320px;z-index:30;transform:translateX(-2400px) skewX(-14deg);pointer-events:none}` plus one div per colour.
Text pill (safe zone): `.txt{position:absolute;top:352px;left:120px;width:660px;height:150px;line-height:150px;border-radius:75px;text-align:center;white-space:nowrap}` (x 120-780, y >= 352 for Shorts).
Proven scene layouts live in `video-projects/talabaty-ad-bold/comp/index.html` (fridge, sofa+phone UI, city parallax + scooter, door handover, table + starburst, end card): copy a scene's `<svg>` block and its tweens, change colours/text.
Verified: loaded by a test composition and passed `hyperframes check`. Not verified: visual quality of the character beyond the existing projects.
