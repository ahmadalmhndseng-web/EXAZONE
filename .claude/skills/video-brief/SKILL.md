---
name: video-brief
description: Mandatory first step for EVERY video/ad/reel request (اعلان، ريلز، فيديو، موشن، مونتاج). Ask the user a short set of brief questions with AskUserQuestion before the storyboard, skipping anything their message or the project already answers. Use whenever a new video job starts.
---

# Video brief: questions before every video job (the user's standing rule)

Order: **brief questions → storyboard (2–3 styles) → pick → draft → «اعتمد»**.

## How to ask
- Use AskUserQuestion, in Arabic, with 2–4 options per question, marking the best option "(مُوصى به)". At most 4 questions per call and **at most 2 calls**.
- Skip a question when the request, an upload or the project folder already answers it (e.g. the brand colours of a client we have worked with). Never ask the same thing twice in one project.
- For an edit of uploaded footage (ريل متحدث), use round 1 only, with question 1 replaced by «شنو تريد من المونتاج؟».
- Write the answers to `ads/<client>/brief.md` (bullets in English or Arabic) and follow them through the storyboard and final.

## Round 1: the basics
1. **نوع الفيديو** (header "النوع"): إعلان موشن جرافيك / ممثلين AI يتكلمون / مونتاج فيديو خام (ريل متحدث) / كلمة بكلمة سريع
2. **المدة** ("المدة"): 10ث (ستوري) / 15ث (مُوصى به) / 30ث / 60ث
3. **المنصة والمقاس** ("المقاس"): ريلز وتيك توك 9:16 (مُوصى به) / يوتيوب 16:9 / مربع 1:1 / كل المقاسات
4. **الصوت** ("الصوت"), using only the preferred voices in CLAUDE.md: مؤمل العباس / البزاز علي / زهراء نزار (بنت) / أسامة (شاب). Older options: تعليق عراقي + موسيقى (مُوصى به) / موسيقى ومؤثرات بس / تعليق فصحى / إنكليزي

## Round 2: the content (only what is still unknown)
5. **الرسالة الأهم** ("الرسالة"): offer 2–3 one-line candidate messages drawn from the request, plus "Other" for the user's own words.
6. **الدعوة بالنهاية** ("الدعوة"): حمّل التطبيق / اتصل أو واتساب / زورنا بالمحل / تابع الحساب أو علّق
7. **الوعود المؤكدة** ("الوعود", multiSelect): أسعار أرخص / توصيل سريع (كم دقيقة؟) / عرض أو خصم / متوفر بـ App Store وGoogle Play. Anything left unticked is not claimed in the video.
8. **الشعار والمواد** ("الشعار"): راح أرفع الشعار والصور / استخدم ألوان الماركة وشعار مؤقت / بدون شعار

## Story requests (قصة قصيرة)
- Ask: written only / AI-actor video / motion video; place type (e.g. عراقي ومشاوي); feeling (لمة عائلة، أصدقاء، رومانسي، قصة الشيف); duration + voice.
- If the user first wants text, still write it as narrator lines in a shot table, so «لفيديو» can follow without rewriting.
- When it turns into a video, ask only what is still missing: logo (temporary by default) and the end line (the slogan only, or booking, or address).

## Stories about a real named person (e.g. a student)
- Ask: written or video, angle (challenge / congratulation / inspiration / light), duration plus who speaks (her own voice in first person, or a narrator).
- Never invent personal facts (thesis title, grades, dates). Use only what the user gave and say so.
- Never show an AI-generated face presented as that person. Styles to offer: no-face cinematic (hands, places), a drawn style (blueprint / illustration), or their real photos (scratchpad only, never git).
- Voice: the user wants an **Iraqi** female voice. Use the designed «Dina - Iraqi young female» `hOMjkgNMHVterwRVXO1D` when credits allow, not an MSA library voice.
- The user often answers a question with a correction instead of picking an option (e.g. «بدل اعدته ضع اكرره»). Apply the correction first, then ask the open choice again once. If they still don't pick, choose the first option and say they can switch.

## Optional (only when relevant)
- AI actors: gender and age of the actor, location (بيت، شارع، محل).
- Edit of footage: keep or remove the mistakes, caption style, music on or off.
- Paid generations (images above the free ~3/day): confirm before spending.

## After the answers
Summarise in 3–4 Arabic lines what will be made, then go straight to the `storyboard` skill.
