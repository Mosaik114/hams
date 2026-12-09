# User guide

This guide is for people who want to *use* Hams: on Windows with the installer, or on Linux (see [Linux](#linux)).
Developers who work on the code should start with [development.md](development.md). If something doesn't work, see
[troubleshooting.md](troubleshooting.md); for hardware requirements and measured speeds, see [hardware.md](hardware.md).

Hams turns speech into text at your cursor. You press a hotkey, speak, press it again, and the text is pasted into
whatever window has focus. Speech recognition runs on your own computer with
[faster-whisper](https://github.com/SYSTRAN/faster-whisper). An optional local LLM via [Ollama](https://ollama.com)
can tidy up the text or answer a spoken question.

> **Use it**
> 1. Click where the text should go, press **`Ctrl+Shift+Space`**, speak, press it again: the text is pasted there.
> 2. Press **`Ctrl+Shift+Alt+Space`** instead to *Ask AI*: your spoken question goes to Ollama, the answer is pasted.
> 3. Everything else is behind the tray icon: settings, setup assistant, help, the last five transcripts.

## Install

1. Download `Hams-Setup-<version>.exe` from the
   [latest release](https://github.com/Mosaik114/hams/releases/latest).
2. Run it. Hams installs for your Windows user only, without admin rights and without Python, into
   `%LOCALAPPDATA%\Programs\Hams` (about 257 MB). The installer adds a Start menu entry, **Hams Dictate**, and offers two options:
   *Start Hams when I sign in to Windows* (on by default) and a desktop icon (off by default).
3. **Windows warning about an unknown publisher.** The installer and `Hams.exe` are not code-signed. Microsoft
   Defender SmartScreen may show *"Windows protected your PC"*. Click **More info → Run anyway**. If *Smart App
   Control* is switched on (Windows 11), it can block unsigned programs without offering that button; see
   [troubleshooting.md](troubleshooting.md#windows-blocks-the-installer-or-hamsexe). Only do this for a file you
   downloaded from the release page above.

Hams needs no other software for dictation. Ollama is optional (see [Optional: Ollama](#optional-ollama)).

## First start

The first start downloads the speech recognition model, so it needs an internet connection once. After that, Hams
works offline.

On first start, the setup assistant walks you through six pages. Only the speech model is required; everything
else can be left as it is with *Next*. You can run the assistant again later from *Settings → General → Setup
assistant → Run again*, the tray menu (*Setup assistant …*), or with `Hams.exe --setup`.

1. **Welcome.** The interface language (English or German; *System language* follows Windows) and the language you dictate
   in. See [Dictation languages](#dictation-languages).
2. **Graphics card.** With an NVIDIA graphics card, Hams offers to download NVIDIA's official CUDA libraries (cuBLAS,
   cuDNN and NVRTC, published by NVIDIA on PyPI, a one-time download of 1.37 GB, about 2 GB unpacked; about 3.4 GB
   must be free while it unpacks). Without them, or without an NVIDIA card, Hams runs on the CPU, which works but is
   slower. The download is checked against pinned SHA-256 hashes, continues where it stopped after an interruption,
   and lands in `%LOCALAPPDATA%\Hams\cuda`. The same download is available from a terminal:

   ```powershell
   Start-Process -Wait -NoNewWindow "$env:LOCALAPPDATA\Programs\Hams\Hams.exe" -ArgumentList '--install-gpu-support'
   ```

   Restart Hams afterwards if you used the terminal.
3. **Speech model.** Hams suggests *Turbo* (1.6 GB) with a GPU and *Small* (486 MB) without one, and downloads it
   with a progress bar. [hardware.md](hardware.md) has measured speeds for every model.
4. **Microphone.** Pick a device and say a few words; a level bar shows whether Hams hears you.
5. **Text cleanup (optional).** If Ollama is running, Hams can download the default cleanup model through it
   (several GB). If not, cleanup stays off and *Get Ollama* opens the Ollama download page in your browser. After
   installing Ollama, press *Check again*, or run the assistant again later. See [Optional: Ollama](#optional-ollama).
6. **Ready to dictate.** The two shortcuts, the model status, and an invitation to try it right away.

Every download can be cancelled and retried.

While the model loads, the Hams window says *Loading model …*. When it shows *Ready · Turbo* (or the model you
chose), you can dictate.

## Daily use

### Dictation

| Hotkey | Mode | What happens |
|---|---|---|
| `Ctrl+Shift+Space` | Dictation | record → transcribe → (optional) clean up with Ollama → paste |
| `Ctrl+Shift+Alt+Space` | Ask AI | record → transcribe → send to Ollama as a question → paste the answer |

1. Click into the window where the text should go (an editor, a chat box, a browser field).
2. Press `Ctrl+Shift+Space`. A short tone plays and the Hams window shows *Recording* with a level meter.
3. Speak.
4. Press `Ctrl+Shift+Space` again. Hams transcribes, then pastes the text at the cursor.

The status line tells you what happened: *Pasted*, *Pasted · without cleanup* (Ollama was off or not reachable),
*No speech detected*, or *No microphone signal*. A recording stops by itself after 300 seconds
(`[audio] max_recording_seconds`). You can also start and stop with the button in the Hams window.

Hams pastes by putting the text on the clipboard and sending `Ctrl+V`. The text **stays on the clipboard**
afterwards, so you can paste it again elsewhere. If Windows clipboard history (`Win+V`) is on, it is kept there
too.

### Ask AI (prompt mode)

*Ask AI* needs Ollama. Press `Ctrl+Shift+Alt+Space`, speak a question or a task ("write a polite reply saying I'll be
late by ten minutes"), press the hotkey again. Hams sends the transcribed text to the *Ask AI model* in Ollama and
pastes the answer instead of your words. Long answers take a few seconds; the window shows *Writing answer …* meanwhile. Without Ollama
you get *AI answer failed — Ollama isn't responding*.

### Window and tray icon

Hams shows a small floating window and an icon in the notification area (system tray; it may be behind the `^`
arrow). Started from the Start menu, after installing or after an update, Hams shows its window. Started
automatically when you sign in to Windows, it starts in the tray without a window. Closing or hiding the window
doesn't quit Hams: it keeps running in the tray and the hotkeys keep working. The first time you hide it, a
notification says so. Right-click the tray icon for:

- **Show or hide window**
- **Settings …**
- **Setup assistant …**: the setup assistant from the first start
- **Help …**: opens this user guide in your browser
- **Recent transcripts**: the last five texts of this session. Clicking one copies it to the clipboard again. This
  list lives in memory only and is empty after a restart.
- **Free memory now**: gives the graphics memory of the speech model back at once, and the memory of the cleanup
  model in Ollama if Hams loaded it (see [Graphics memory](#graphics-memory))
- **Quit**

With *Settings → General → Save transcripts* on, every pasted text is also saved as a plain-text file in
`%LOCALAPPDATA%\Hams\transcripts` (or the folder you pick under *Settings → General → Location* with *Change*;
*Open* shows it in Explorer), named after the date and time (`2026-11-13_09-41-07.txt`), and deleted after
30 days (`[output] keep_days`, `0` keeps them forever). It is off in a new installation; an installation from
before this option keeps saving, without a time limit, until you change it. Delete these files whenever you like;
Hams does not read them back.

Only one Hams runs at a time. Starting it again from the Start menu brings the window of the running Hams to the
front (handy when the window is hidden); `Hams.exe --settings` opens its settings instead.

## Settings

Open the settings from the gear icon in the Hams window or from the tray menu. Changes there are saved immediately
to your configuration file.

| Section | What you can change |
|---|---|
| Recording | microphone, live input level |
| Transcription | Whisper model (download, switch, delete downloaded models), dictation language, hardware in use, *Free graphics memory after* and *Free it at once for games* (see [Graphics memory](#graphics-memory)) |
| AI | text cleanup on/off, cleanup model, Ask AI model, Ollama status; *Download* for a cleanup model that isn't installed yet |
| Shortcuts | both hotkeys, each with *Change* (see [Changing the hotkeys](#changing-the-hotkeys)); *Restart* button for when hotkeys stop responding |
| General | sound on start/stop, *Save transcripts* and their *Location*, *Level at the pointer*, light or dark appearance, interface language, *Tell me about updates*, *Check for updates now* / *Update now*, *Edit* for the glossary, *Run again* for the setup assistant |
| About & help | the installed version, *Open* for this user guide and for [troubleshooting](troubleshooting.md), *Open* for the log folder, *Create* for a diagnostic report (see [Reporting a bug](troubleshooting.md#reporting-a-bug)) |

Model switches and dictation language apply from the next recording. The interface language applies after a
restart (the settings offer a *Restart* button).

### Graphics memory

The speech model takes about 2 GB of graphics memory (*Turbo* on an NVIDIA card). When you have not dictated for a
while, Hams gives that memory back, so games and other programs get it: after 10 minutes by default (*Settings →
Transcription → Free graphics memory after*: *Never*, 2, 5, 10 or 30 minutes, 1 hour). While a game runs, Hams gives
it back after 30 seconds already, and also unloads its cleanup model from Ollama if Hams loaded it (*Free it at once
for games*, on by default). A game counts when it fills a whole monitor (also borderless, also on a second monitor
while the graphics memory gets low), and so does any program that leaves less than 1.5 GB of graphics memory free.
Hams only looks at window positions and the memory figures Windows shows in the Task Manager; it never looks into
the game, so anti-cheat software has no reason to mind. *Free memory now* in the tray menu does both right away.

Nothing changes for dictating: the hotkey loads the model again while you speak (about 3 seconds on an RTX 5070), so
only a very short dictation right after a long pause waits a moment. On the CPU the same frees main memory instead.

### Changing the hotkeys

In *Settings → Shortcuts*, press **Change** next to a hotkey, then press the new combination. Esc (or the ×)
cancels and keeps the old one. While Hams waits for the keys, both hotkeys are paused, so pressing the old
combination doesn't start a recording.

A new combination needs Ctrl, Alt or Win (Shift alone isn't enough); only function keys work on their own. Hams
refuses combinations Windows keeps for itself or that would break typing (for example Alt+Tab, Win+L, Ctrl+C,
Ctrl+V, F12), the combination the other Hams hotkey already uses, and combinations another program has registered
(*… is in use by another app*). An accepted combination works immediately, without a restart, and is saved to
`[hotkeys]` in `config.toml`. **Default** (shown while changing a hotkey that differs from its default) restores
`Ctrl+Shift+Space` for dictation or `Ctrl+Shift+Alt+Space` for *Ask AI*.

On Linux, KDE manages the hotkeys of the desktop portal: change them in *System Settings → Keyboard → Shortcuts*.

### The configuration file

Everything, including options that have no control in the settings window, lives in

```
%APPDATA%\Hams\config.toml        (Linux: ~/.config/hams/config.toml, or $XDG_CONFIG_HOME/hams)
```

Hams creates it on first start. All available keys and their defaults are documented in
[`hams/config.default.toml`](../hams/config.default.toml); you only need to put the keys you want to change into
your own file. Quit Hams before editing the file by hand, and start it again afterwards. Examples:

```toml
[hotkeys]
transcript = "ctrl+alt+d"      # modifiers: ctrl, shift, alt, win; key: a letter, digit, F1–F24, space, …
prompt = "ctrl+alt+p"

[ollama]
cleanup_enabled = false        # paste the raw Whisper text (fastest)

[audio]
max_recording_seconds = 120
```

The settings window writes the same `[hotkeys]` keys (see [Changing the hotkeys](#changing-the-hotkeys)). To turn
off the update check (see [Privacy](#privacy)):

```toml
[updates]
check = false
```

The most useful keys:

| Section | Key | Purpose |
|---|---|---|
| `[model]` | `size`, `device_priority`, `release_after`, `release_for_games` | Whisper model (`tiny` … `large-v3`, `turbo`) and the devices to try (`["cpu"]` keeps the GPU free); on each device Hams tries `float16` → `int8_float16` → `int8` (GPU) or `int8` → `float32` (CPU). Minutes without dictation before the model gives its memory back (`0`, `2`, `5`, `10` (default), `30` or `60`; `0` never), and whether a game or tight graphics memory gets it after 30 seconds (default `true`) |
| `[transcription]` | `language`, `vad_filter` | dictation language (see [Dictation languages](#dictation-languages)); silence removal before recognition |
| `[ollama]` | `cleanup_enabled`, `model_transcript_cleanup`, `model_prompt_generate`, `keep_alive`, `url`, `cleanup_prompt_file`, `cleanup_temperature` | `cleanup_enabled = false` pastes the raw text, the fastest option; `cleanup_temperature` (default `0`, up to `2`) only affects cleanup, not *Ask AI* |
| `[hotkeys]` | `transcript`, `prompt` | global shortcuts (dictation and *Ask AI*) |
| `[audio]` | `device`, `max_recording_seconds` | microphone by name or index, auto-stop |
| `[output]` | `save_transcripts`, `keep_days`, `transcripts_dir` | keep each pasted text as a file (default off), for how many days (default 30, `0` forever) and where (an absolute folder; empty is `%LOCALAPPDATA%\Hams\transcripts`) |
| `[ui]` | `language`, `appearance`, `sound_feedback`, `sound_start`, `sound_stop`, `cursor_level` | interface language `"auto"` (default), `"de"`, `"en"`, `"ru"`, `"es"`, `"fr"`, `"ar"` or `"tr"`; light or dark; tones on or off; which tone plays at the start and the end (`"soft"`, `"classic"` or `"custom:<name>"`, see *Settings → General*); the level animation beside the mouse pointer while recording (default `true`, Windows only) |
| `[updates]` | `check` | daily update check via `api.github.com` (default `true`, `false` turns it off) |

**Interface language.** Hams speaks German, English, Russian, Spanish, French, Arabic and Turkish (*Settings →
General → Language*, each language named in itself). With `language = "auto"` (*Automatic*), Hams follows the
operating system's display language (Windows: the user's UI language; Linux: `LC_ALL`, `LC_MESSAGES` or `LANG`) and
uses English for any other. Arabic is laid out right to left: text on the right, controls on its left. On Linux,
Tk cannot shape Arabic, so *Automatic* picks English there. A new language applies after a restart; the settings
window says so and has a *Restart* button.

**Cleanup prompts.** The instructions to Ollama are [`hams/prompts/cleanup.txt`](../hams/prompts/cleanup.txt)
(German dictation) and [`hams/prompts/cleanup.en.txt`](../hams/prompts/cleanup.en.txt) (all other languages). A
custom file set with `[ollama] cleanup_prompt_file` is used for every language.

**Upgrading from *Wisper*.** Versions from before the rename used the working title *Wisper*. On first start Hams
copies `%APPDATA%\Wisper` (Linux: `~/.config/Wisper`) to the new folder once; the old folder is left untouched.

## Dictation languages

The interface language and the language you *speak* are separate settings. Without a choice of its own, the
dictation language follows the interface (Russian, which has no dictation language of its own here, gets
*Automatic*).

Dictation languages: German, English, French, Spanish, Italian, Dutch, Polish, Portuguese, Turkish, Arabic, or
**Automatic**, where
Whisper detects the language of each recording before transcribing it. Change it under *Settings → Transcription →
Dictation language*, or set `[transcription] language` to `"de"`, `"en"`, `"fr"`, `"es"`, `"it"`, `"nl"`, `"pl"`,
`"pt"` or `"auto"`.

- If you always speak the same language, pick it explicitly. *Automatic* can misjudge very short recordings
  (a word or two).
- The Whisper models are multilingual, so switching costs no download and no restart.
- Hams does not translate. The Ollama cleanup is told to keep the language you spoke. Its instructions are
  German for German dictation and English (naming the language) for every other one.
- Each language has its own Whisper hint sentence for the glossary words. With *Automatic*, a detected language
  outside the list is transcribed without glossary hints and cleaned up with neutral English instructions.
- All accuracy and speed measurements in this project were made in German ([evaluation.md](evaluation.md)) or on short synthetic English
  and German samples ([hardware.md](hardware.md)). The other languages work but are not benchmarked.

## Glossary: names and special words

Whisper sometimes misspells names, products or jargon. The glossary fixes that. Open it with *Settings → General →
Glossary → Edit*: a window lists the **words** Hams spells exactly as written and the **fixed corrections** ("heard
as → correct"). Type into the field and press *Add* (any script works: "Hüseyin", "عبد الله"); click an entry to
change it, the bin deletes it. With more than a dozen entries a search field narrows both lists. Every change is
saved at once and applies from the next dictation.

The glossary stays a plain file, created from a template (German or English, depending on your dictation language)
the first time; the window keeps its comments and order, and *Open as file* opens it in your default editor for
anyone who prefers the text. The file is

```
%APPDATA%\Hams\glossary.toml          (Linux: ~/.config/hams/glossary.toml)
```

Installations from version 1.0 or earlier have it under the German name `glossar.toml`; Hams keeps using that file
if it exists. Save the file, and the next dictation uses it: Hams checks for changes before every recording, no
restart needed. If Windows asks which program to use, pick Notepad or any text editor.

```toml
# Words Whisper should know. Put the important ones first; keep the list short.
words = ["Hams", "Kubernetes", "Dr. Nguyen", "ACME Cloud"]

# Fixed corrections "heard = meant". Case on the left doesn't matter; only whole words are replaced.
[replace]
"Cuba Netties" = "Kubernetes"
"Acme Cloud" = "ACME Cloud"
```

- `words` are passed to Whisper as hints, so it recognises them more often. The Ollama cleanup is also told not to
  change these spellings. Whisper only reads roughly the first 200 tokens of hints, so a long list doesn't help.
- `[replace]` is applied to every transcript after recognition, for mishearings that always come out the same way.
- The German key names `woerter` and `ersetzen` work as well; both styles are accepted in either template. Use one
  style per file.

## Optional: Ollama

Without Ollama, Hams pastes exactly what Whisper recognised. That is the fastest option and often good enough.
With Ollama, Hams can:

- **clean up** each dictation (punctuation, filler words, obvious recognition errors), and
- answer spoken questions with **Ask AI**.

To set it up, no terminal needed:

1. Install Ollama from [ollama.com/download](https://ollama.com/download) and start it (it runs in the tray).
2. Run the setup assistant again: *Settings → General → Setup assistant → Run again*. On the *Text cleanup* page it
   finds Ollama and offers to download the default model, `qwen3.5:9b`, with a progress bar. It is several
   gigabytes and wants a GPU with enough free VRAM next to Whisper to be quick. Alternatively, *Settings → AI* shows
   a *Download* button whenever the selected cleanup model isn't installed.
3. In *Settings → AI*, switch on *Clean up text* and choose the cleanup model and the *Ask AI* model. The status line
   there says *Ollama is running* when Hams can reach it.

Other models can be added in the Ollama app, or with `ollama pull <model>` in a terminal; Hams lists every installed
model. Smaller models work too.

**What cleanup will and won't do.** Cleanup asks the model to fix spelling, punctuation and fillers, nothing
else, and runs it at temperature 0, so the same dictation gives the same text every time. Before pasting, Hams
checks the answer and pastes the raw transcript instead when the answer

- repeats part of the instructions (the model echoed its prompt),
- is much longer than what you said,
- has different digits (a phone number with an extra digit looks just as plausible as the right one; a number the
  model spelled out, "6" → "six", also falls back), or
- keeps less than half of your words (an answer, a translation or a rewrite instead of a cleanup).

A leading "Here is the corrected text:" is removed. The log notes when this happens, with lengths only, never the
text. Known limitation: dictation that is itself a request to the model, such as "Make this more formal: …", can
still be carried out instead of cleaned when the result keeps enough of your words. To dictate such sentences
safely, switch cleanup off for them, or use *Ask AI* when you do want the answer. Measurements:
[evaluation.md](evaluation.md#llm-cleanup-quality).

If Ollama is slow (more than 30 s for cleanup) or not running, Hams pastes the raw text instead and says so
(*Pasted · without cleanup*). Hams talks to Ollama at `http://127.0.0.1:11434`. A different address can be set with
`[ollama] url`; anything other than the local machine must use `https://`.

## Updating Hams

When a new version is out, Hams says so once with a tray notification and keeps a notice in the tray menu and under
*Settings → General* (see [Privacy](#privacy) for how the check works and how to turn it off). *Check for updates
now* asks at once and says whether you have the latest version.

**With one click** (the installed Windows app): *Update now*, in the settings row or in the tray menu.

1. Hams downloads `Hams-Setup-<version>.exe` (about 75 MB) in the background; the row shows the progress, and the
   cross cancels it.
2. It checks the file against the release's `Hams-Setup-<version>.exe.sha256`. Only files from this repository's
   releases are accepted; without a matching checksum nothing is installed, and the row says why.
3. If you are dictating, the update waits until the text is pasted. Then Hams quits, the setup installs silently
   with the options you chose before, and Hams starts again (in the tray if it was there).

Your settings, glossary, transcripts, downloaded speech models and GPU libraries are kept, and the setup assistant
doesn't open again. The setup's log is `%LOCALAPPDATA%\Hams\logs\update-setup.log`.

**By hand** (and from a source checkout or on Linux, where one-click updates are not offered): click *View* (or open
the [latest release](https://github.com/Mosaik114/hams/releases/latest)), download the setup, quit
Hams (tray icon → *Quit*) and run it.

To go back to an older version, uninstall Hams (answer *No* when asked about your data) and install the older setup
from the [releases page](https://github.com/Mosaik114/hams/releases).

## Linux

Hams runs on Linux as well. It is made for **Kubuntu / KDE Plasma on Wayland** and the system setup uses `apt`, so
Ubuntu-based distributions are the easy path. Other desktops and distributions may work but are untested; global
hotkeys need a desktop that supports the XDG Desktop Portal *GlobalShortcuts* (KDE Plasma 6 does). There is no
installer yet: you run Hams from a copy of the repository.

**Short way.** After step 1 below, `linux/install.sh` does steps 2 to 5: it runs the system setup (with `sudo`),
installs `uv` if it is missing (it asks first), creates `.venv`, installs Hams and offers the menu entry and
autostart. `linux/install.sh --help` lists its options. The steps below do the same by hand.

**1. Get the code.**

```bash
sudo apt install git curl
git clone https://github.com/Mosaik114/hams.git
cd hams
```

**2. One-time system setup** (needs `sudo`, then a reboot):

```bash
sudo bash linux/setup-system.sh
```

It installs `python3-tk` (windows), `libportaudio2` (microphone and sounds), `wl-clipboard` (clipboard on Wayland)
and `gir1.2-ayatanaappindicator3-0.1` (tray icon), and adds a udev rule that lets the logged-in user use
`/dev/uinput`: Wayland doesn't let programs send keystrokes to other windows, so Hams pastes through its own virtual
keyboard. Add `--with-nvidia-driver` to also install the NVIDIA driver Ubuntu recommends (`ubuntu-drivers install`);
without that flag your driver setup is left alone. `sudo bash linux/setup-system.sh --remove` takes the
`/dev/uinput` permission back. Reboot when it is done.

**3. Install Hams** with [uv](https://docs.astral.sh/uv/) (it fetches the right packages quickly):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh      # installs uv; open a new terminal afterwards
uv venv --system-site-packages --python /usr/bin/python3 .venv
uv pip install --python .venv/bin/python -e ".[cuda]"   # with an NVIDIA GPU
# without an NVIDIA GPU:  uv pip install --python .venv/bin/python -e .
```

`--system-site-packages` lets Hams use Tk and the tray library from step 2.

**4. Start it.**

```bash
.venv/bin/python -m hams
```

The setup assistant opens, as on Windows. The first time Hams registers its hotkeys, KDE asks you to confirm them;
you can change them later in *System Settings → Keyboard → Shortcuts*.

**5. Optional: Start menu entry and autostart.**

```bash
.venv/bin/python hams/setup_autostart.py            # remove again with --remove
```

This adds Hams to the application menu (KDE needs that entry to assign the hotkeys to Hams) and starts it at login as
a systemd user service. `linux/show-hams.sh` brings the window to the front, or starts Hams if it isn't running;
bind it to a key or a panel button. Starting Hams a second time does the same.

On Linux the files are in `~/.config/hams` (`config.toml`, `glossary.toml`, `setup.json`) and `~/.local/share/hams`
(`logs`, `transcripts`); the Whisper models are in `~/.cache/huggingface/hub`. To update, run
`git pull` in the folder and repeat the `uv pip install` line. To uninstall, run `setup_autostart.py --remove`,
`sudo bash linux/setup-system.sh --remove`, and delete the folder.

Not on Linux: the level animation beside the mouse pointer (*Settings → General → Level at the pointer*). Under
Wayland a program may neither read the pointer position outside its own windows nor place a window there, so the
switch has no effect on Linux.

## Uninstall

Windows Settings → Apps → Installed apps → **Hams Dictate** → Uninstall.

The uninstaller removes the program folder (`%LOCALAPPDATA%\Programs\Hams`), the Start menu and desktop entries,
and the autostart entry. It then asks two questions, both answered *No* by default:

| Folder | Contents | Deleted |
|---|---|---|
| `%APPDATA%\Hams` | `config.toml`, `glossary.toml` (older installs: `glossar.toml`), `setup.json` (setup assistant state) | only if you answer *Yes* |
| `%LOCALAPPDATA%\Hams` | `logs\`, `transcripts\`, `cuda\` (GPU libraries, about 2 GB) | only if you answer *Yes* |
| `%USERPROFILE%\.cache\huggingface\hub` | the Whisper models Hams downloaded (`models--Systran--faster-whisper-*`, `models--mobiuslabsgmbh--faster-whisper-large-v3-turbo`) | only if you answer *Yes* to the second question, which shows their size; nothing else in that cache is touched |

The Whisper models sit in the shared Hugging Face cache (or wherever `HF_HUB_CACHE` / `HF_HOME` point), which other
programs may use too; that is why the question defaults to *No*. You can also delete single models in *Settings →
Transcription → Downloaded models* before uninstalling. Ollama and its models are a separate program; uninstall it
separately if you no longer need it.

A silent uninstall (`unins000.exe /SILENT`) asks nothing and keeps all user data and the models.

If you upgraded from an old version that was still called *Wisper*, a folder `%APPDATA%\Wisper` may also exist.
Hams copied it once and never touches it again; you can delete it yourself.

## Privacy

Your audio and your text are processed on your computer. Hams has no account, no telemetry and no analytics. Its
only check-in is an update check that you can turn off (see below).

**What is stored locally**

- Transcripts: the last five in memory for the tray menu, gone when Hams quits. As files in
  `%LOCALAPPDATA%\Hams\transcripts` only with *Settings → General → Save transcripts* (`[output]
  save_transcripts`; off in a new installation), and deleted after `[output] keep_days` (default 30 days; `0` keeps
  them). The retention also applies to files saved earlier, at every start.
- Logs: `%LOCALAPPDATA%\Hams\logs\hams.log` (rotated at 1 MB, three old files kept). The log contains timings,
  settings, model names and text *lengths*, never the dictated text.
- Diagnostic report: `%LOCALAPPDATA%\Hams\hams-report.txt`, only when you create one (*Settings → About & help*).
  Hams never sends it anywhere.
- Recordings are not saved to disk. Audio exists in memory only until it is transcribed.
- The clipboard keeps the last pasted text (see [Dictation](#dictation)).

**Network connections Hams makes**

| When | Host | What is sent |
|---|---|---|
| Downloading a Whisper model (first start, or choosing a new one) | `huggingface.co`, which redirects the large file to its download CDN (hosts under `hf.co`) | standard HTTP requests for the public model files; no audio or text |
| Every time a model is loaded (each start, each switch) | `huggingface.co` | a metadata request asking whether the cached model is current. Without internet this fails silently and the cached copy is used |
| `--install-gpu-support` / GPU step of the setup assistant | `files.pythonhosted.org` (PyPI) | download of three pinned NVIDIA wheels (cuBLAS, cuDNN, NVRTC) |
| Cleanup step of the setup assistant or *Download* in *Settings → AI*, if you start the model download | your local Ollama, which then downloads the model from its own registry (`ollama.com`) | the model name |
| *Get Ollama* in the setup assistant | opens `https://ollama.com/download` in your web browser | nothing from Hams |
| Update check: at start, at most once every 24 hours unless turned off, and when you click *Check for updates now* | `api.github.com` (`/repos/Mosaik114/hams/releases/latest`) | a plain HTTPS request without account or identifier (generic user agent `Hams-update-check`); the answer is the latest version number and the names of its files. Nothing is downloaded; offline or on errors the daily check shows nothing |
| *Update now* (only when you click it) | `github.com` release downloads of this repository, redirected to GitHub's download CDN | standard requests for the setup file and its `.sha256` file |
| *View* on the update notice | opens the release page on `github.com` in your web browser | nothing from Hams |
| *User guide*, *Troubleshooting* in *Settings → About & help*, *Help …* in the tray menu | opens the page on `github.com` in your web browser | nothing from Hams |
| Text cleanup, *Ask AI*, warm-up at the hotkey, unloading Hams' own model when a game runs or graphics memory is tight, or from *Free memory now*, status check every 5 s while the settings window is open | `127.0.0.1:11434` (your local Ollama), or the `[ollama] url` you configured | the transcript and the instructions, only to that address |

Nothing else; Hams has no crash reporting. The level animation at the mouse pointer is drawn by Hams itself and
sends nothing anywhere. `api.github.com` is the one outbound host the update check adds.
When GitHub lists a newer release, Hams says so once as a tray notification and keeps a calm notice in the tray
menu and under *Settings → General* until you update, open it or dismiss it (×) for that version. It downloads
and installs only when you click *Update now* (see [Updating Hams](#updating-hams)). The time of the last check and
the dismissed version are kept in `%LOCALAPPDATA%\Hams\update-check.json`. **To turn the check off**, switch off
*Settings → General → Tell me about updates*, or set `check = false` under `[updates]` in `config.toml`; Hams then makes no request to GitHub at all. If you point
`[ollama] url` at another machine, your transcripts go to that machine; Hams then requires HTTPS.

Ollama itself is a separate program with its own network behaviour (for example `ollama pull` downloads from
`ollama.com`); see Ollama's documentation.
