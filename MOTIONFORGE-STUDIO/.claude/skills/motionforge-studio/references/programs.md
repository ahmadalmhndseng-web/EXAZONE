# Claude Code, Google Antigravity, and the person's own computer

The studio is the same everywhere: plain commands, no feature of one program. Both programs share one studio, in `~/motionforge-studio`, so models are downloaded once, and a project begun in one goes on in the other.

| | Claude Code | Antigravity |
|---|---|---|
| The skill lies in | `~/.claude/skills/motionforge-studio`, in one project `.claude/skills/` | `~/.gemini/config/skills/motionforge-studio`, older versions `~/.gemini/antigravity/skills/`, in one project `.agents/skills/` |
| Called by name | `/motionforge-studio` | `/motionforge-studio` |
| Hand over a file | the tool that sends files, if there is one | write the full path and open the file in the editor; a picture can also be shown in an artifact |

* "Send the picture" or "send the video" in this skill means: put it in front of the person in the way this program has. Never only say that it exists.
* Where the skill says stop and wait, end the turn. A plan the program approves by itself, or an automatic review, is not the person's yes to a preview.
* Long commands (`setup`, `preview`, `export`, `render.mjs`) go in the background; look at their output now and then. If the program asks before it runs commands or reaches the network, say in a sentence what the command does.
* On the person's own computer nothing is temporary: files stay in `PROJECTS`. The `.mfs` file is still the way to another computer.
* No tool to look at pictures: open `frames.jpg` in the editor and ask the person to check it with you. Do not call it checked.

## Windows

The studio runs inside WSL (Ubuntu); the program itself stays in Windows. `install.ps1` prepares it. Run every command of this skill through it, from the folder the person has open:

```powershell
wsl bash "/mnt/c/Users/<name>/.claude/skills/motionforge-studio/scripts/studio.sh"
wsl /home/<linux name>/motionforge-studio/.venv/bin/mfs menu studio-projects/<client>
```

`C:\Users\x` is `/mnt/c/Users/x` in there. Projects land in the open folder, in `studio-projects`, so the videos can be opened from Windows. Arabic text in a command is safest in a file (`--brief brief.json`, `--script script.txt`), saved as UTF-8.

On Linux the same without `wsl`: once `sudo bash <this skill>/scripts/prepare-linux.sh`, then `studio.sh`.

## Mac

Apple processor only (M1 or newer). Once: `brew install ffmpeg node python@3.13`.
