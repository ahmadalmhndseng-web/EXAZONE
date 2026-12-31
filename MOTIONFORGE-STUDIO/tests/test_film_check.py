"""The check before a film is sent must find what is broken, and leave a sound film alone."""
import subprocess

import numpy as np
import pytest

from mfs_qc import film

FPS, W, H, SECONDS = 30, 180, 320, 8


def speech(seconds=SECONDS):
    """Syllables of noise in the band of a voice: loud and quiet, never the same twice."""
    rng = np.random.default_rng(3)
    x = film._band(rng.standard_normal(seconds * film.SR))
    beat = np.repeat(rng.choice([0, 0.4, 1, 1], seconds * 5), film.SR // 5)
    return x / np.abs(x).max() * beat * 0.6


def shots():
    """Four shots of moving stripes, two seconds each."""
    y, x = np.mgrid[0:H, 0:W]
    v = np.zeros((SECONDS * FPS, H, W), np.uint8)
    for i in range(len(v)):
        n = i // (2 * FPS)
        v[i] = 40 + 45 * n + 30 * np.sin((x * (n % 2) + y * (1 - n % 2) + i) / (9 + 4 * n))
    return v


def write(path, v, sound):
    wav = path.with_suffix(".f32")
    np.asarray(sound, "f4").tofile(wav)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(film.SR), "-ac", "1", "-i", str(wav),
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], input=v.tobytes(), check=True)
    return path


def bad(items, check=None):
    return [i for i in items if i["level"] != "pass" and check in (None, i["check"])]


SAID = [("ماك", 0.2, 0.5), ("بوك", 0.5, 0.9), ("بأنسب", 1.4, 1.9), ("سعر", 1.9, 2.4), ("تواصلوا", 4.0, 4.6), ("ويانا", 4.6, 5.0)]
SHOWN = [("ماك بوك", 0.2), ("بأنسب سعر", 1.4), ("تواصلوا ويانا", 4.0)]


def test_a_sound_film_passes(tmp_path):
    v = speech()
    f = write(tmp_path / "a.mp4", shots(), v + 0.02 * np.sin(np.arange(len(v)) * 0.05))
    out = film.check(f, SHOWN, SAID, v, hits=[2, 4, 6], music="own")
    assert not bad(out), bad(out)
    assert {"voice in time", "voice over music", "words in time", "spelling", "transitions", "music", "sound of transitions", "first two seconds"} <= {i["check"] for i in out}


@pytest.mark.parametrize("late, level", [(0.08, "warn"), (0.2, "fail"), (-0.2, "fail")])
def test_a_shifted_voice_is_found(tmp_path, late, level):
    v = speech()
    f = write(tmp_path / "a.mp4", shots(), np.roll(v, int(late * film.SR)))
    i, = bad(film.voice(f, v), "voice in time")
    assert i["level"] == level and ("late" if late > 0 else "early") in i["message"] and f"{abs(late) * 1000:.0f}"[0] in i["message"]


def test_a_sound_track_that_begins_late_in_the_file_is_found(tmp_path):
    v = speech()
    f, g = write(tmp_path / "a.mp4", shots(), v), tmp_path / "b.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-itsoffset", "0.25", "-i", str(f), "-map", "0:v", "-map", "1:a", "-c", "copy", str(g)], check=True)
    i, = bad(film.voice(g, v), "voice in time")
    assert i["level"] == "fail" and "late" in i["message"]


def test_a_voice_that_repeats_itself_is_not_called_late(tmp_path):
    t = np.arange(SECONDS * film.SR) / film.SR
    v = 0.5 * np.sin(2 * np.pi * 600 * t) * (t % 0.46 < 0.25) * np.linspace(0.6, 1, len(t))    # louder and louder: the next beat fits best
    assert not bad(film.voice(write(tmp_path / "a.mp4", shots(), v + 0.02 * np.sin(t * 3)), v), "voice in time")


def test_a_voice_that_drifts_away_in_the_second_half_is_found(tmp_path):
    v = speech()
    x = v.copy()
    x[len(x) // 2:] = np.roll(v, int(0.15 * film.SR))[len(x) // 2:]
    i, = bad(film.voice(write(tmp_path / "a.mp4", shots(), x), v), "voice in time")
    assert i["t"] >= 4


def test_music_that_covers_the_voice_is_found_where_it_does(tmp_path):
    v = speech()
    m = film._band(np.random.default_rng(8).standard_normal(len(v)))
    m = m / np.abs(m).max() * np.where(np.arange(len(v)) > 4 * film.SR, 0.9, 0.02)
    i, = bad(film.voice(write(tmp_path / "a.mp4", shots(), v + m), v), "voice over music")
    assert 3 <= i["t"] <= 5


def test_a_stray_picture_a_scrap_and_an_empty_moment_are_found(tmp_path):
    v = shots()
    v[40] = 255 - v[200]
    v[118:120] = 250 - v[100:102]
    v[150:162] = 90
    out, _ = film.transitions(*film.pictures(write(tmp_path / "a.mp4", v, speech())))
    found = {round(i["t"], 1): i["message"] for i in bad(out, "transitions")}
    assert "single" in found[1.3] and "tenth" in found[3.9] and "empty" in found[5.0], found


def test_flashing_is_found():
    v = np.full((60, 40, 24), 20, np.uint8)
    v[10:40][np.arange(30) % 6 < 3] = 240
    assert bad(film.transitions(v, 30)[0], "flashing")


def test_words_before_or_after_their_time():
    late = film.words([("ماك بوك", 0.2), ("بأنسب سعر", 2.6), ("تواصلوا", 3.2)], SAID)
    assert [(i["t"], "after" in i["message"]) for i in bad(late, "words in time")] == [(2.6, True), (3.2, False)]
    # a title that stands from the start and a card after the last word are not captions
    assert not bad(film.words([("تواصلوا ويانا", 0), ("ماك بوك", 0.1), ("بأنسب سعر", 5.4)], SAID), "words in time")


def test_a_slip_of_one_letter_is_found_and_grammar_is_not():
    wrong = bad(film.words([("بانسب شعر", 1.4)], SAID), "spelling")
    assert len(wrong) == 1 and "شعر" in wrong[0]["message"]
    assert not bad(film.words([("بأنسب السعر", 1.4), ("سعرك", 1.9), ("وتواصلوا", 4)], SAID), "spelling")


def test_numbers_nobody_gave_and_stand_ins_are_found():
    said = [*SAID, ("256GB", 5, 6)]
    out = film.words([("خصم 20%", 1), ("٢٥٦", 5), ("0770 123 4567", 7), ("اسم المحل", 7)], said, known='{"cta": {"handle": "07701234567"}}')
    assert ["20" in i["message"] for i in bad(out, "numbers")] == [True]
    assert len(bad(out, "stand-in")) == 1


def test_a_film_that_begins_without_words_and_cuts_without_sound():
    assert bad(film.words([("بأنسب", 2.0)], SAID), "first two seconds")
    out = film.sounds([1, 2, 3, 4], [], "own", plain=True)
    assert {i["check"] for i in bad(out)} == {"music", "sound of transitions"}


def test_the_moments_are_laid_out(tmp_path):
    f = write(tmp_path / "a.mp4", shots(), speech())
    assert film.sheet(f, [film.item("x", "warn", "look", 2.0, [4.0])], tmp_path / "m.jpg").exists()
    assert film.sheet(f, [film.item("x", "pass", "fine", 2.0)], tmp_path / "n.jpg") is None


def test_the_words_of_a_drawn_film_are_noted_without_changing_it(tmp_path):
    """render.mjs info notes 'word',second pairs. What reel.js does stays the same, in every example."""
    import json

    from mfs_core import paths
    skill = paths.ROOT / ".claude/skills/motionforge-studio"
    src = (skill / "reel/scripts/render.mjs").read_text()
    js = src[src.index("const noted="):src.index("const NOTE=")]
    (tmp_path / "n.mjs").write_text("import fs from 'fs';import vm from 'vm';\n" + js + """
const s="const V='#2e1065',X='محل',N=3;lead('ماك',w(1,'ماك'),{thin:[['برو',w(1,'برو',1)-.1]],key:'ماك',y:4});say(2,'سعر',{y:5});list('رام',[['16GB',T+1]],{});";
const run=c=>{const out=[],f=(...a)=>out.push(a);vm.runInNewContext(c,{w:(n,s,k=0)=>n+k,T:7,lead:f,say:f,list:f,TEXTS:globalThis.T=[],__text:(a,b)=>{if(typeof b==='number')T.push([a,b]);return b}});return JSON.stringify(out)};
const a=run(s),b=run(noted(s));for(const f of process.argv.slice(2))new vm.Script(noted(fs.readFileSync(f,'utf8')));
console.log(JSON.stringify({same:a===b,texts:T,plain:plain(s).map(x=>x[0])}))""")
    films = [str(f) for f in skill.glob("*/example/reel.js")]
    assert len(films) >= 5
    r = subprocess.run(["node", str(tmp_path / "n.mjs"), *films], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    got = json.loads(r.stdout)
    assert got["same"] and got["texts"] == [["ماك", 1], ["برو", 1.9], ["16GB", 8]]
    assert {"محل", "سعر", "رام"} <= set(got["plain"])
