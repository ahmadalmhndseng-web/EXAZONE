# إعلان طلباتي — 9:16

- الملف النهائي: `talabatey_ad_9x16.mp4` — 1080×1920، 60fps، 23.5 ث، صوت AAC بمستوى −14.6 LUFS / −1.6 dBTP.
- الصور: لقطات شاشة التطبيق والشعار كما وصلت من العميل (`src/`). القصّات في `crops.py`.
- الخط: Tajawal (رخصة OFL، `fonts/OFL.txt`).
- الموسيقى والمؤثرات: مؤلّفة بالكود في `audio.py` (بدون أي مقطع خارجي).
- لا ادعاءات جديدة: الخصومات (30٪، 50٪) و«توصيل مجاني» مأخوذة من واجهة التطبيق نفسها.

إعادة البناء (Python 3 + numpy + Pillow + ffmpeg):

```sh
python3 render.py video.mp4
python3 audio.py raw.wav
ffmpeg -i video.mp4 -i raw.wav -c:v copy -af volume=-0.7dB -c:a aac -b:a 256k -shortest -movflags +faststart talabatey_ad_9x16.mp4
```

## نسخة 3D — `talabatey_ad_3d_9x16.mp4`
نفس التقطيع والنصوص والموسيقى، لكن كل عنصر كرت مجسّم بسماكة في منظور حقيقي (`render3d.py`):
الكرت ينقلب بين الأقسام، الشبكة تدور مع الكاميرا، شاشة التطبيق لوح مائل، مربع 50% ينقلب فيصير البانر، والشعار والزر بارزان.

```sh
python3 render3d.py video3d.mp4
python3 audio.py raw.wav
ffmpeg -i video3d.mp4 -i raw.wav -c:v copy -af volume=-0.7dB -c:a aac -b:a 256k -shortest -movflags +faststart talabatey_ad_3d_9x16.mp4
```
