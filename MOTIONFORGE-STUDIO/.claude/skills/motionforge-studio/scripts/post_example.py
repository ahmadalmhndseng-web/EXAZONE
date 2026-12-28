"""The carousel the person approved as the standard, as a plan to learn from and to take shapes from:
python3 post_example.py plan.json, then mfs social P --load plan.json in a project made with mfs new P --post.

One object of the topic (here the hose of a blood pressure monitor) runs through all slides and draws each thought in one line.
For another client take another object, other shapes, other colours. Do not send this one again with new words.
"""
import json
import math
import sys

Y = 930  # the height at which the line leaves every slide, on both sides
IN, OUT = [[-120, Y], [0, Y], [110, Y]], [[970, Y], [1080, Y], [1200, Y]]


def arc(x, y, r, a, b, n):
    return [[round(x + r * math.cos(math.radians(a + (b - a) * i / n))), round(y + r * math.sin(math.radians(a + (b - a) * i / n)))] for i in range(n + 1)]


# lines that enter on the left, draw something between y 440 and 930, and leave on the right
STRAIGHT = [*IN, [300, Y], [540, Y], [780, Y], *OUT]
KNOT = [[-120, Y], [0, Y], [140, 900], [330, 760], [560, 690], [780, 760], [850, 900], [740, 1040], [540, 1080], [330, 1030], [230, 890], [330, 740], [560, 800], [720, 960], [660, 1130], [480, 1120],
        [430, 960], [560, 840], [760, 830], [900, 900], [1080, Y], [1200, Y]]
BUBBLE = [*IN, [230, 922], [330, 880], [420, 806], [540, 790], [690, 788], [800, 755], [838, 660], [815, 540], [730, 472], [540, 460], [350, 472], [262, 540], [240, 650], [268, 750], [330, 815], [420, 890],
          [560, 928], [760, Y], *OUT]
CUP = [*IN, [330, Y], [520, Y], [650, 900], [712, 800], [738, 640], [742, 545], [690, 520], [540, 520], [390, 520], [338, 545], [342, 640], [368, 800], [430, 905], [540, 975], [720, 970], [860, 940], *OUT]
HEART = [*IN, [250, 922], [410, 885], [560, 800], [710, 690], [785, 595], [770, 505], [698, 458], [610, 472], [540, 538], [470, 472], [382, 458], [310, 505], [295, 595], [370, 690], [520, 800], [670, 885],
         [830, 922], *OUT]
CIRCLE = [*IN, [270, Y], [430, 915], *arc(540, 690, 205, 70, -250, 12), [650, 915], [810, Y], *OUT]
# parts that stand on the straight line or are added to a shape
HANDLE = [[738, 610], [810, 592], [864, 645], [846, 730], [780, 772], [712, 770]]
CHAIR = [[[372, 706], [352, 800], [334, 912]], [[296, 440], [318, 540], [342, 640], [366, 690], [430, 706], [560, 706], [680, 706], [728, 728], [742, 790], [752, 912]]]
QUESTION = [[832, 960], [848, 880], [830, 800], [770, 730], [675, 690], [550, 678], [410, 702], [315, 785], [302, 890], [365, 985], [460, 1065], [520, 1150], [540, 1250], [540, 1360]]  # on a cover, `wide` 120


def tube(points, wide=50, color="hot"):
    return {"tube": points, "wide": wide, "color": color}


def point(n, ground, head, advice, *drawing, dark=False):
    """One thought: a few large words, the drawing, one short advice."""
    return {"ground": ground, "layers": [*drawing, {"puff": head, "box": [60, 64, 1020, 384], "color": "white" if dark else "main", "fat": 12, "lh": 1.28},
                                         {"sticker": f"غلط {n}", "at": [905, 455], "size": 46, "turn": 7, "fill": "hot", "color": "white"},
                                         {"type": advice, "box": [80, 1040, 1000, 1285], "color": "white" if dark else "ink", "size": 82, "lh": 1.35}]}


SLIDES = [
    {"ground": ["main", "#056660"], "layers": [tube(KNOT), {"puff": "تقيس ضغطك|غلط؟", "box": [60, 90, 1020, 560], "color": "white", "fat": 14, "lh": 1.12},
                                               {"sticker": "5 أخطاء نسويها بالبيت", "at": [540, 1235], "size": 58, "turn": -3}]},
    point(1, "light", "تسولف|وإنت تقيس", "اسكت لحد|ما تطلع القراءة", tube(BUBBLE), *({"ball": [x, 672, 34], "color": "main"} for x in (420, 540, 660))),
    point(2, "soft", "توّك شارب|قهوة", "انتظر نص ساعة|وبعدين قيس", tube(HANDLE), tube(CUP)),
    point(3, ["#ffd9cf", "#ffc2b0"], "ظهرك|بلا سند", "اسند ظهرك|وخلي رجليك على الأرض", *map(tube, CHAIR), tube(STRAIGHT)),
    point(4, ["ink", "deep"], "إيدك|نازلة", "حطها على الطاولة|بمستوى قلبك", tube(HEART), dark=True),
    point(5, "light", "قست أول|ما وصلت", "ارتاح 5 دقايق|وبعدين قيس", tube(CIRCLE), tube([[540, 690], [540, 560]], 34, "main"), tube([[540, 690], [625, 735]], 34, "main"), {"ball": [540, 690, 30], "color": "main"}),
    {"ground": ["main", "#056660"], "layers": [tube(STRAIGHT), {"puff": "هسه|قيس صح", "box": [70, 160, 1010, 780], "color": "white", "fat": 14, "lh": 1.12},
                                               {"sticker": "احفظ البوست لوقت القياس", "at": [540, 1060], "size": 54, "turn": -3},
                                               {"type": "إذا بقت القراءة عالية، راجع طبيبك", "box": [90, 1160, 990, 1230], "color": "white", "size": 50}]}]
PLAN = {"topic": "أخطاء قياس الضغط بالبيت", "brand": "", "colors": {"main": "#087f79", "hot": "#ff5a3c", "light": "#fff4e6", "ink": "#0b3238", "deep": "#04383a", "soft": "#b9f3e6"},
        "fonts": {"display": "almarai:800", "body": "almarai:400"}, "thumbnails": [], "carousel": SLIDES, "caption": ""}

if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(PLAN, f, ensure_ascii=False, indent=1)
