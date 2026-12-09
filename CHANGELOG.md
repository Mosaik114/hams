# Changelog

All notable changes to Hams. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions
follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.3.9] – 2026-12-09

### Changed
- **The repository is now called `Mosaik114/hams`.** Update checks, downloads, links in the app and in the docs, the
  installer and the winget manifests use the new address. GitHub forwards the old one, but Hams 1.3.8 and older
  only take one-click updates from the old address: there the update notice opens the release page instead, and the
  setup is installed by hand once.

## [1.3.8] – 2026-12-08

### Added
- **Choose the signal tones.** New in *Settings → General*: **Start sound** and **Stop sound**, each *Soft* (a small
  glass bell, rising at the start and falling at the end) or *Classic* (the old pitches). Choosing one plays it. In
  the configuration file: `[ui] sound_start` and `sound_stop` (`"soft"`, `"classic"` or `"custom:<name>"`).
- **Sounds of your own.** **Your own sounds → Add …** takes any common audio file (WAV, MP3, OGG, FLAC, M4A …), up to
  three. Silence at the start is dropped, anything past 3 seconds is cut with a short fade, and the level is brought
  to that of the built-in tones; the row says when a file was shortened. **Remove …** deletes one again, and a start
  or stop that used it goes back to *Soft*. The sounds are kept as small WAV files in the data folder (`sounds`); a
  missing file plays *Soft* instead of nothing.

### Changed
- **The tones no longer hurt in headphones.** *Soft* is the new default on Windows too (Linux already had it). The
  classic tones are now a quiet sine instead of the loud PC-speaker beep of `winsound.Beep`, and every tone plays
  through the normal sound output, at its volume.

### Security
- **filelock 4.3.3** (pulled in by the model download through huggingface-hub) instead of 4.2.10, which has
  known vulnerabilities fixed in 4.3.0.

## [1.3.7] – 2026-11-18

### Added
- **Hams gives the graphics memory back while you don't dictate.** After 10 minutes without dictation the speech
  model hands its memory to games and other programs (measured with *Turbo* on an RTX 5070: about 2.2 GB down to
  0.15 GB; the rest is the graphics driver's own share and stays). The hotkey loads it again while you speak, so a
  normal dictation does not wait; only a very short one right after the pause may take a moment. New in *Settings →
  Transcription*: **Free graphics memory after** (*Never*, 2, 5, 10, 30 minutes, 1 hour) and **Free it at once for
  games** (on: while a game runs or the graphics memory is tight, after 30 seconds, and the AI cleanup model in
  Ollama too if Hams loaded it). New in the tray menu: **Free memory now**. In the configuration file: `[model]
  release_after` and `release_for_games`.
- **Games are recognised on every monitor, also borderless.** Besides Windows' own full-screen state, Hams counts a
  window in front that fills its whole monitor, and it watches the graphics memory as the Task Manager shows it: when
  less than 1.5 GB would stay free with the speech model loaded, the model goes after 30 seconds, game or not
  (Blender, Stable Diffusion, a game in a window). A full-screen window on a second monitor counts once the memory
  gets low (2.5 GB), so a video there does not make Hams reload after every pause. Hams only reads window positions
  and the system's memory counters; it opens no other program, so anti-cheat software has nothing to see. The log
  says which signal freed the memory.
- If loading the model again fails (a game filled the graphics memory, a driver reset), Hams loads it anew and falls
  back to the processor if it must, and says so calmly; if nothing works, the window says *The speech model no
  longer loads* with a **Restart** button. A dictation is never lost because the model was resting: every
  transcription checks for it and loads it itself.

### Changed
- **Faster start.** A second start (Start menu while Hams runs) and the restart without RedirectionGuard no longer
  load the speech engine (faster-whisper, CTranslate2 and the CUDA libraries, about half a gigabyte) only to quit;
  the running Hams loads it on its model thread, after the window, the hotkeys and the tray are there.
- **The first dictation after the start is no longer slower:** on the GPU the model transcribes one second of
  silence right after loading (measured 1.8 s for the first transcription without it, 0.13 s after it).
- **Ollama is warmed up when you press the hotkey, not at the start of Hams,** where it loaded 2–8 GB next to the
  speech model also on days nobody dictated. It keeps its model for 10 minutes instead of 30 (`[ollama]
  keep_alive`); a configuration with the old default `"30m"` gets the new one, any other value stays.
- **Ollama on this computer is reached past the system proxy,** so a company proxy or a missing network no longer
  makes it "unreachable".
- The log names the time since the process began at the start, the graphics memory Hams itself holds (loaded,
  parked, loaded again) and the compute type CTranslate2 really uses. CTranslate2 4.8.5 or later is required.

## [1.3.6] – 2026-11-17

### Fixed
- **Speech models load again on Windows with developer mode (error 448).** The setup (Inno Setup 6.7 and later)
  switched on Windows' *RedirectionGuard* for itself, and Windows handed it on to the Hams it started: after the
  install, after *Update now* and from the *Start Hams* tick. Such a Hams could not follow the links the Hugging
  Face cache creates where Windows allows them (developer mode), so every model download and load failed with
  "untrusted mount point" (error 448), and *Try again* never helped. Three layers now:
  - The setup no longer switches RedirectionGuard on (`RedirectionGuard=no`); it only writes to the user's own
    folders, where the guard protects nothing.
  - A Hams that finds RedirectionGuard on its process anyway (started by an older setup or another program)
    starts itself once more from the Windows shell, without it, and quits – once, never in a loop. *Update now*
    from such a Hams starts the setup from the shell as well.
  - The model cache holds no links any more: downloads are stored as plain files, and links already there are
    replaced by the files they pointed to (as hard links, so no extra space), silently, before any model access.
    If a cache is still unreadable, Hams reads its own models one by one, and deleting a model works all the same.
  - The restart starts Hams in its own program folder, and the old Hams quits only once the new one holds the
    single-instance lock: if the shell does not start it (it does not say), the old one simply keeps running
    instead of leaving the user with no Hams. No restart when another Hams runs already.
- **The diagnostic report names no account in log tracebacks either:** paths quoted with doubled backslashes
  (`C:\\Users\\<name>`) slipped through before.
- Replacing a cache link no longer leaves a half copy behind when the disk fills up in the middle, and two model
  accesses at the same moment no longer both start the replacement.

### Changed
- **Own message when Windows will not let Hams into the model folder** (error 448, unreachable files): "Windows
  won't let Hams into the folder for speech models. Please quit Hams, open it again from the Start menu and try
  once more." with the Windows error number as its code, instead of "The download didn't work (OSError)" – also
  when the model does not *load*, instead of "could not be loaded on GPU or CPU".
- **OneDrive has its own advice** (errors 358–405, a file OneDrive does not hand over): "OneDrive isn't handing
  over the folder for speech models right now. Please check that OneDrive is running and signed in, then try
  again."
- **A setup started with administrator rights asks first** ("Install anyway?", *No* offered), because only there
  the missing RedirectionGuard would matter. Silent, it stops – except for Hams' own *Update now*, with UAC off
  (no boundary to protect), or with `/ALLOWADMIN=1`. A normal double-click installs as always.
- Model downloads also set the hub's own `HF_HUB_DISABLE_SYMLINKS=1`, for hub versions that read it.
- The diagnostic report says whether RedirectionGuard is on for Hams, and every setup build log names the Inno
  Setup version it was compiled with. CI installs one fixed Inno Setup version (6.7.1) and checks it.
- **Installer smoke test end to end:** the setup installs and starts Hams, and the Hams it starts after an update
  runs without RedirectionGuard – also when the program that started the update had it (then Hams comes back
  through the Windows shell). On a developer machine it runs as a test instance (`build.ps1 -TestInstance`,
  `smoke_test.ps1 -TestInstance`, `--test-instance`): own AppId, folders, lock and events, no hotkeys, so the
  real Hams is never touched.

## [1.3.5] – 2026-11-17

### Fixed
- **A model download that kept failing repairs itself.** A broken unfinished piece left in the model cache (for
  example after an uninstall or a cut connection) made every attempt fail the same way, and *Try again* could not
  help: the download resumed the piece and the server refused it (HTTP 416). Now Hams removes that piece by itself
  and starts once more from the beginning; the user only sees normal progress. Network trouble still keeps the
  piece, so the next attempt resumes it. After such a failure, *Try again* starts clean.
- **Model downloads work behind antivirus programs and company networks that look into HTTPS.** Avast, Kaspersky,
  ESET or a company proxy sign the connection with a certificate of their own, which only the Windows certificate
  store knows. The update check trusted it, the model download (its own certificate list, certifi) did not, and
  failed although the internet worked. Model downloads now check against the Windows store too (`truststore`, a
  new dependency); certificates are still checked, never switched off.
- **An installed model loads without internet.** faster-whisper asked the model server at every start, even with
  the model on the disk; behind a broken proxy the model then never loaded. Hams now loads an installed model from
  the disk alone and only asks the server if that fails.

### Changed
- **Download messages in everyday words:** each says what is wrong and what to do now ("No internet connection.
  Check your internet and try again."). New messages for a busy download site (HTTP 429, *try again in a few
  minutes*), for a fault there (HTTP 5xx), and for a download that a protection program or the network blocks
  (a certificate or proxy problem, *try another Wi-Fi such as the phone's hotspot*), which used to say "No
  internet connection". Every failure but a full disk carries a short code for support (the HTTP status or the
  innermost error type); the setup assistant shows it as its own quiet line under the sentence.
- **A dropped connection or a busy download site is tried again by itself:** after 5 and after 20 seconds, with
  a visible countdown ("Trying again in 5 s …") in the setup assistant, the settings and the main window. Cancel
  works during the countdown. Only when that did not help does the message appear. A blocked connection is not
  tried again: an antivirus does not change its mind in 20 seconds.
- **Help report in the setup assistant:** under a failed download (Whisper model, GPU libraries, Ollama model)
  the assistant offers *Create help report*, which writes the same diagnostic report as *Settings → Info & help*
  and shows the file selected in Explorer, and *Copy*, which puts the report on the clipboard to paste into a mail
  or a chat. *Try again* stays the main button.
- **The diagnostic report names no account:** the user's own folder (`C:\Users\<name>`) appears as
  `%USERPROFILE%`, since the report is meant to be sent.

## [1.3.4] – 2026-11-17

### Added
- **Updates with one click** (Windows app): *Settings → General* has *Check for updates now*, which says at once
  whether you have the latest version. With a newer one, *Update now* (in that row or in the tray menu) downloads
  `Hams-Setup-<version>.exe` in the background with visible progress, checks it against the release's
  `Hams-Setup-<version>.exe.sha256`, waits if a dictation is running, then quits, installs silently and starts
  Hams again. Without a matching checksum, or from any address other than this repository's release downloads,
  nothing is installed and the row says why. The daily check is now called *Tell me about updates*.
- **SHA-256 file with every release:** the release workflow publishes `Hams-Setup-<version>.exe.sha256` next to
  the installer and checks the two against each other before publishing.
- **Seven interface languages:** German, English, Russian, Spanish, French, Arabic and Turkish, each named in
  itself under *Settings → General → Language*; *Automatic* follows the Windows display language. Arabic reads
  right to left: Windows shapes and orders the text (no extra library), the layout is mirrored (text on the right,
  controls on its left, tabs from the right), and every text uses a font with Arabic letters. The main window
  grows a little where a language needs longer shortcut names.
- **Dictation in Turkish and Arabic,** each with a Whisper hint sentence in its own language. German is unchanged
  word for word.
- **The glossary in the app:** *Settings → General → Glossary → Edit* opens a window with the words and the fixed
  corrections: add, change (click the entry) and delete, a search field for long lists, any script in the text
  fields ("Hüseyin", "عبد الله"). It saves into the same `glossary.toml` and keeps its comments and order; *Open as
  file* is still there.
- **Where transcripts are saved:** a *Location* row under *Save transcripts* shows the folder, with *Change* (folder
  picker, only folders Hams can write to) and *Open* (Explorer, created if needed); `[output] transcripts_dir` in
  `config.toml`. The retention (`keep_days`) applies to the chosen folder.

### Changed
- **Dictation language without a choice** follows the interface language where Hams has one (Turkish, Arabic,
  Spanish, French), else *Automatic* (Russian).
- **README, user guide and SECURITY.md** describe the one-click update and its single new network access.

## [1.3.3] – 2026-11-16

### Changed
- **Light mode is now "Kalkweiß":** an almost neutral off-white instead of the cream paper, with white plates,
  a lighter ink edge and quieter separators. Accent and dark mode are unchanged.
- **README:** the screenshots, the demo and the social preview show the new light look.

## [1.3.2] – 2026-11-16

1.3.2 is the first release after 1.3.0 and includes everything from 1.3.1: that version was tagged, but its CI run
failed on an unstable test and it never came out as a release.

### Included from 1.3.1
- **Level at the pointer (Windows):** while you dictate, a small pill with seven level bars follows the mouse
  pointer (turquoise for dictation, purple for *Ask AI*), at the refresh rate of the monitor, click-through and
  hidden over full-screen games and videos. On by default; *Settings → General → Level at the pointer* switches it
  off. It replaces `[integrations] cursor_dot`.
- **Found as "Hams Dictate"** in the Start menu, on the desktop, under Windows *Apps* and in the setup wizard; the
  app, its folders, settings and `Hams.exe` keep the name Hams.
- **New look, "Tusche und Aquarell",** in light and dark, with one painted base for all controls and Nunito for
  headings and buttons.
- **Smoother settings window:** resizable at every edge, smooth while resizing, quick tab switches, and every free
  area of a window moves it.
- **Fixes** for the focus ring, greyed-out rows, pressing and sliding off buttons, a leak in the click areas,
  scaling after a monitor change, the setup assistant (Escape, a "Next" that stayed locked after a model download)
  and selection lists that reacted only on their text.

The details are in the 1.3.1 section of `CHANGELOG.md`.

### Changed
- **README:** shorter, with the screenshots next to the text they explain, a section for reviewers, and how to
  verify a download (SHA-256 and build provenance). The project history moved to `docs/development.md`.
- **Repository layout:** the ruff rules moved into `pyproject.toml`, the Windows coverage settings to
  `.github/coverage-windows.ini`, the assistant context to `.claude/CLAUDE.md`. A code of conduct (Contributor
  Covenant 2.1) and a social preview image were added.

### Fixed
- **Steady test suite:** worker threads in the tests no longer stall on Tk images that earlier tests left behind;
  the suite now frees them on the Tk thread after every test. This made the queue test fail at random on Linux CI.

## [1.3.1] – 2026-11-16

### Added
- **Level at the pointer:** while you dictate, a small paper pill with seven level bars sits just above and to the
  left of the mouse pointer and follows it (turquoise for dictation, purple for *Ask AI*), so you can see that Hams
  is listening without looking at its window. Clicks go through it, it never takes the focus and it keeps clear of
  the pointer and the screen edges. On by default; *Settings → General → Level at the pointer* (`[ui]
  cursor_level`) switches it off at once. Windows only. It follows at the refresh rate of the monitor under the
  pointer (240 Hz on a 240 Hz screen, in step with the compositor) and stays hidden over full-screen games and
  videos.

### Changed
- **Found as "Hams Dictate":** the Start menu entry, the desktop icon, the entry under Windows *Apps* and the
  setup wizard carry the name *Hams Dictate*. The app itself is still called Hams; its folders, settings, the
  autostart entry and `Hams.exe` keep their names, and an update replaces the old *Hams* shortcuts.
- **New look, "Tusche und Aquarell":** paper background, a fine ink edge and a stone side under every control,
  calm turquoise accents, in light and dark. Headings and buttons use Nunito (SIL Open Font License, bundled and
  loaded only for Hams). The settings and the setup assistant share one painted head with the Hams mark; its
  wash and a calm ink line keep clear of the title and the close button at any width.
- **All controls share one base** (`ui_kit.BaseControl`, a painted stone): the label sits on the middle of the
  face and sinks with it when pressed, and every button is as wide as its word needs. Selection fields draw their
  text with Tk (no more Arial), the tab row is a slim row of word-wide tabs, round buttons are larger with a real
  gear, level meter and status dot are larger and inked, row hover has round corners, popovers have the ink edge.
- **Resizing the settings is smooth:** while an edge is dragged, the content stays where it is and only the window
  grows; it is laid out once on release (about 2 ms per step instead of 60–95 ms).
- **Switching tabs is quick also the first time:** the hidden pages are laid out ahead in quiet steps after the
  window appears and after every resize.
- **Moving a window works from any free area,** not only from the title: every part of the window background
  (header, margins, text on the background) moves it, one position per idle round. One shared piece
  (`ui_kit.WindowChrome`) does this for the main window, the settings and the setup assistant; each of them used to
  carry its own copy.
- **The settings window can be resized** at every edge and corner (smallest 400 × 420 logical pixels); the content
  follows the width, and the size is kept in `[ui] settings_width`/`settings_height`.
- **Tray icon:** colours follow the taskbar theme, errors have a colour of their own, and every drawn size is used.
- **"Info & Hilfe"** is less crowded: the buttons measure themselves, the report buttons stand under their text.

### Removed
- **`[integrations] cursor_dot` is gone:** Hams draws the level at the pointer itself and sends nothing to other
  programs. A settings file with `cursor_dot = true` keeps the level at the pointer on, without a warning.

### Fixed
- **The focus ring shows only after keyboard use,** never after a mouse click (a turquoise ring stood around the
  selected tab), and it is drawn on the control's own edge instead of around it, so no control is indented 4 px.
- **Greyed-out rows stay readable** ("Ollama erreichbar" had a contrast of 1.3:1).
- **Pressing works like a Windows button:** slide off to cancel, slide back to press again; rows have a pressed look.
- **Clicking the rim of a plate no longer moves the window.**
- **No more leak in the click areas:** every popover left 18 Tcl commands behind.
- **Every window notices a move to a monitor with another scaling,** not only the main window.
- **The settings window is no layered window after its hidden prebuild** any more, which made resizing dearer.
- **Setup assistant:** Escape closes it, the close question goes away when the download it asked about ends, the
  close button is centred, and lines mark where the page continues above or below.
- **Entries of a selection list, and switch rows, react on their whole area.** Clicking the free space right of the
  text in a list (the model choice, for example) did nothing, and the hover flickered between the parts of a row.
  Rows and list entries now join all their parts through one bind tag (`ui_kit.PressArea`), and a click fires on
  release over the area, like a button.
- **"Next" in the setup assistant no longer stays locked after a model download.** The row said "Downloaded and
  ready" from the download's message while "Next" asked a fresh cache scan; when the two disagreed, the page was a
  dead end. The app now keeps one list of installed models (`ModelManager.installed_models`) for the settings and
  the assistant, a download only counts as done when the model file is really there, and a blocked "Next" is
  written to the log with its reason.

## [1.3.0] – 2026-11-14

### Changed
- **The settings window opens almost at once.** It is built once, hidden, a few seconds after the start, and from
  then on only shown and hidden; each time it is shown it first takes over the current state. Measured on the Tk
  thread (hidden desktop, 100 % DPI, `tools/ui_benchmark.py`): first opening 1,447 ms → 53 ms, opening again
  307 ms → 23 ms. On Windows the window is laid out once ahead, fully transparent and off screen; Tk maps it
  without activating it, so no focus moves.
- **Rounded surfaces render about 30 times faster, pixel for pixel the same.** Large surfaces are stretched from a
  small template instead of being drawn at four times their size (compared on 2,184 shape and size combinations:
  not one pixel differs). Switching between light and dark: 393 → about 110 ms.
- **Smooth scrolling and 120 frames a second.** Mouse wheel, arrow and page keys glide to their target instead of
  jumping 40 px; a precision touchpad, which reports fractions of a notch, now scrolls at all. Animations run every
  8 ms (was 16) with a 1 ms Windows timer while something moves, and measure time with the fine clock (Python's
  `time.monotonic` advances in 15.6 ms steps on Windows, which doubled frames). Tk has no vertical sync, so frames
  are regular but not locked to the display.
- **The level meter is redrawn about 60 times a second** (was 16), only while the window is visible (0.4 ms per
  tick; the Tk thread of an open settings window uses about 3 % of one core instead of 1 %).
- **The model cache is read in the background.** The first scan after a while took about half a second on a cold
  disk and froze the window; the rows now show the last known state until the answer arrives.
- The fonts for text drawn into images (select fields) are looked up once instead of walking the whole Windows
  font folder on every drawing (about 90 ms per opening, 300 ms per theme switch).
- Internal: the settings window is no longer six mixins sharing undeclared state. Each group is a section object
  that owns its widgets (`settings_sections.Section`: build once, `sync` on show, `on_hide`); the microphone list
  with level meter is one `LevelMonitor`, shared by the settings and the setup assistant (audit finding 11).
  `tools/ui_benchmark.py` measures opening, scrolling, animation, theme switch and the assistant reproducibly.

## [1.2.2] – 2026-11-13

### Changed
- **The error and recording red in the dark theme is now a clear red** instead of a salmon tone that read like the
  old orange next to the turquoise accent: tint `#F37C7C` (was `#F0806A`; 6.33:1 on the window, 4.66:1 on controls),
  fill `#B03030` with hover `#9C2B2B` and pressed `#862525` (was `#B0392A`/`#9C3225`/`#872B20`; white text 6.34:1,
  7.52:1, 9.11:1). The light theme's reds and both warning ochres are unchanged.

## [1.2.1] – 2026-11-13

### Changed
- **The brand colour is now turquoise**: logo, app and window icon, tray icon and the accent in both themes
  (buttons, focus ring, switches, checkmarks). The fill is `#0B7D72` (white text 5.01:1), the tint `#0A786E` in the
  light theme (5.08:1 on the window) and `#2AC8A6` in the dark theme (7.86:1). Status colours (recording, AI, error,
  warning, success) are unchanged.

## [1.2.0] – 2026-11-13

Fixes and restructuring from the independent code audit (see the [review log](https://github.com/Mosaik114/hams/blob/main/docs/reviews.md)).

### Changed
- **Transcripts are no longer saved to disk by default.** *Settings → General → Save transcripts*
  (`[output] save_transcripts`) switches it on; `[output] keep_days` (default 30, `0` = forever) deletes older files
  at every start and after each save. The tray history does not need the files and works as before. A settings file
  from before this option has no `[output]` keys and keeps the old behaviour (save everything, keep it forever)
  until you change it.
- The recording-state messages to an external cursor-dot overlay (a separate tool) are now an optional integration,
  `[integrations] cursor_dot`, off by default; nothing is sent unless it is on. With it on, the receiver window is
  looked up once and cached instead of 20 times a second.
- Fewer settings: Whisper and Ollama internals that the settings window never showed are now fixed in the code with
  their measured values (`[model] compute_priority`, `[transcription] beam_size`, `word_timestamps`,
  `condition_on_previous_text`, `without_timestamps`, `[ollama] stream_prompt`/`stream`, `warmup_on_start`). Old
  files that still carry them load as before; a value that differs from the fixed one is ignored with one warning.
- A `[model] size` outside Hams' model list is still loaded as given, now with a warning in the log; the separate
  validation pass that could no longer fail is gone.
- Settings are written with `tomlkit` instead of a hand-written text editor (new dependency). Comments, order and
  line endings stay as before, and a settings file with an inline table, a dotted key or a multi-line string can now
  be saved; before, such a file refused every change from the settings window.
- Development: ruff targets Python 3.11, matching `requires-python`; the `tomli` fallback for 3.10 is gone, and
  comments that only told the history of the code were rewritten or removed.
- Development: the application is no longer one object built from six mixins. The Tk shell (main window and tray)
  owns plain objects without Tk - `Recorder`, `ModelManager`, `Pipeline`, `OllamaClient`, `UpdateNotice` - which
  report through two small interfaces (`StatusSink`, `ModelEvents`). Behaviour is unchanged. See
  [architecture](docs/architecture.md#structure).
- Development: every Ollama request goes through one `OllamaClient`; `tools/cleanup_eval.py --options` no longer
  patches `urlopen` for the whole process.
- Development: importing `hams.config` has no side effects any more; `hams/bootstrap.py` sets up the log, the user
  file, the settings and the colour scheme explicitly. Microphone queries moved to `hams/audio_devices.py`.
- Development: identifiers and log messages are English throughout, enforced by a test; the log of a support report
  is now English as well.
- Development: tests check behaviour instead of source text, and the tests named after the third review moved into
  their topic files.

### Removed
- Unused code that only tests called (`PrimaryButton`, `rounded_image`, `separator`, `focus_chain`, `icon_names`,
  `catalog_ids`, `i18n.placeholders`, `PROMPT_PLAIN_SYSTEM`, `PRODUCT_NAME_AR`, `IS_LINUX` and a settings helper);
  what the tests need now lives in `tests/`.
- The import guard that hid `torch` and `transformers` while faster-whisper loaded. It only helped environments that
  happen to have `torch`, never the installer. Registering cuBLAS/cuDNN for the GPU stays.

### Fixed
- **48 kHz or stereo in `[audio]` turned every dictation into gibberish.** Nothing converted the audio, so Whisper got
  it three times too slow or interleaved, without an error. Hams now always records 16 kHz mono, which is what
  Whisper takes; `sample_rate` and `channels` are no longer settings. An old file that still sets another value is
  ignored with one warning in the log.
- **A microphone plugged in after Hams started did not show up** in the settings or the setup assistant until a
  restart: PortAudio only lists devices when it starts. Opening the microphone list now re-reads the devices in the
  background (never while recording) instead of on the window's thread.
- **An older clipboard content could be pasted** when the clipboard did not confirm the new text within
  `[clipboard] paste_timeout`: Hams sent `Ctrl+V` anyway. It now pastes only a confirmed text; otherwise the window
  says *Copied, not pasted* and asks you to press `Ctrl+V`.
- An unplugged microphone that was chosen by name showed "Recording not started" instead of *Microphone
  unavailable* with its name.
- A single malformed answer from a running Ollama switched the cleanup off for a minute, as if Ollama were offline.
  Only a connection failure does that now; a bad answer pastes that one dictation raw and the next one asks again.
- The settings showed "Device unavailable" for a moment after opening instead of the real reason (for example *No
  microphone found*).

## [1.1.2] – 2026-11-13

Fixes from the third independent review ([review log](https://github.com/Mosaik114/hams/blob/main/docs/reviews.md#round-3--112)).

### Fixed
- **Starting Hams from the Start menu showed nothing**, also after installing or updating: the window stayed hidden
  and the tray icon is often behind the `^` arrow. Hams now shows its window when started by hand; only the
  autostart at sign-in starts it in the tray (`--background`). The first time the window is hidden, a notification
  says that Hams keeps running in the tray.
- **A glossary saved as ANSI or UTF-16 broke every dictation**, and a UTF-8 file with a byte order mark (Notepad)
  was ignored. The glossary and the settings file are now read as UTF-8 with or without a byte order mark; a file in
  another encoding counts as empty glossary with one warning in the log, and dictation goes on.
- **A settings file in another encoding made *Quit*, *Hide* and *Restart* do nothing.** Saving into it is refused
  instead, and saving the window position can no longer block quitting.
- **The stop hotkey was refused** when the model failed to load during a recording. Stopping always works now;
  messages about the model (error, fallback, failed download) wait until the recording is stopped.
- **A model download finishing late overrode a model chosen meanwhile** (download A, switch to B, A finished → A
  was loaded). The later choice now stays, in the app and in the settings file.
- **Restart and Quit could drop a dictation still being transcribed.** *Restart* now waits with a message until it
  is done; *Quit* waits a few seconds for it and logs what it had to drop. The restart frees the hotkeys before the
  new instance registers them.
- ***Ask AI* pasted nothing** (an empty text) when Ollama returned an empty answer, an error or a cut-off stream.
  That now counts as a failed AI answer: the clipboard stays untouched and the window says so.
- After a refused shortcut in *Settings → Shortcuts*, leaving the window kept both hotkeys switched off until the
  settings were closed. They work again as soon as the capture loses focus.
- The level meter in the settings and the recording no longer open the microphone at the same time, and a failed
  recording start gives the microphone back to the level meter and closes a half-opened device.
- The Ollama model download in the settings no longer touches Tk from its worker thread.

### Changed
- *Settings → About & help → Diagnostic report* names the report file instead of a long wrapping path and has
  *Open* next to *Create*; "1 check failed" / "3 checks failed" instead of "check(s)".
- Error hints point to *Settings → About & help → Diagnostic report* instead of "the log". The GPU step of the setup
  assistant says "NVIDIA's official libraries" instead of "PyPI".
- Python 3.11 or newer is required (it was 3.10 on paper, but the locked dependencies need 3.11). CI also runs the
  Linux tests on Python 3.12.
- Docs: troubleshooting section *The model doesn't load*; the user guide says when the window shows and names the
  *System language* option; the README marks the 3.09 s → 0.72 s comparison as limited comparability and explains
  the independent reviews; `docs/architecture.md` describes the weekly lock refresh instead of Dependabot.

## [1.1.1] – 2026-11-13

Fixes from the second independent review ([review log](https://github.com/Mosaik114/hams/blob/main/docs/reviews.md#round-2--111)), help inside the app, and a
release pipeline that publishes only from green CI.

### Fixed
- **A dictation started while the previous one was still being cleaned up** could lose its *Ask AI* mode and get
  its status overwritten. Recordings now queue: each keeps its own mode and both texts are pasted in order.
- **Ollama dropping the connection mid-answer** (crash, restart, out of memory) lost the dictation. Every Ollama
  error now pastes the raw text; *Ask AI* says the AI failed.
- **A glossary value with a backslash** (`C:\Temp`) broke every dictation, and a value containing its own key was
  applied twice ("Hams App App"). Values are inserted literally and replacements run once, on the final text.
- **A model that failed to load fell back silently** to the previous one and saved that over the user's choice.
  Hams now says *Couldn't load X · still using Y* and keeps the choice.
- **Closing the setup assistant early** started a silent 1.6 GB download. A missing model is now only downloaded
  with visible progress, or the main window offers to finish the setup; closing during a download asks first.
- Two dictations in the same second no longer overwrite each other's transcript file; an interrupted GPU download
  (`IncompleteRead`) resumes instead of failing with a traceback.

### Added
- **About & help in the settings:** the installed version, the user guide and troubleshooting pages, the log folder,
  and *Create* for a diagnostic report. The report runs the self-test in the background, adds the end of the log
  (never dictated text), saves `%LOCALAPPDATA%\Hams\hams-report.txt` and opens it, so a bug report needs no
  terminal. The tray menu has *Help …* for the user guide.
- **Uninstall can remove the speech models:** a second question, *No* by default and never asked in a silent
  uninstall, deletes only Hams' own Whisper model folders from the Hugging Face cache and shows their size first.
- `linux/install.sh` runs the Linux install steps of the user guide (system setup, `uv` after asking, `.venv`,
  Hams without development extras, menu entry and autostart after asking).
- Docs: a Linux section in troubleshooting, `docs/development.md` (from source, tests, installer build, code
  layout), the list of documented optimisations in `docs/evaluation.md`, and every network connection in
  `SECURITY.md`.

### Changed
- One name for the setup assistant everywhere: tray *Setup assistant …*, window title, settings and docs (German:
  *Einrichtungsassistent*).
- A Whisper model that fails to load now says where to look: *Couldn't load · see Troubleshooting*.
- British spelling in the interface (*recognisable*).
- README shortened to the essentials, with a *Use it* box for both hotkeys and a *How it was built* section; the
  developer material moved to `docs/development.md`. The README no longer speaks of "twelve" optimisations, a
  number the repository does not document.
- The PowerShell self-test commands quote the report path, so they also work when the user name contains a space.
- **Releases come only from green CI:** the release job waits for every check, creates the release with the notes
  from this changelog, attaches the installer and adds a build provenance attestation (`gh attestation verify`).
- Python dependencies are re-locked weekly by a workflow (`.github/scripts/lock.sh`) instead of Dependabot, which
  could not update the hash-locked files; CI checks that the lock files match `pyproject.toml`. CI runners are
  pinned, and coverage gates now count branches (93 % Windows, 88 % Linux).

## [1.1.0] – 2026-11-13

Hams becomes an app you can install without Python: a Windows installer, a setup assistant on the first start,
an English interface, several dictation languages and a measured, safer LLM cleanup.

### Added
- **Windows installer** `Hams-Setup-<version>.exe`: per-user, no admin rights, no Python. Start menu entry, optional
  autostart, an uninstaller that asks before deleting user data. Built with PyInstaller and Inno Setup
  (`packaging/`), installed, self-tested and uninstalled in CI, attached to `v*` releases. Not code-signed yet.
- **GPU support on demand:** the installed app downloads the pinned cuBLAS/cuDNN/NVRTC wheels from PyPI (1.37 GB,
  SHA-256 checked, resumable, one install at a time) and keeps only the DLLs in `%LOCALAPPDATA%\Hams\cuda`.
  Without them Hams runs on the CPU from the start.
- **Setup assistant** on the first start (again from Settings, the tray or `--setup`): languages, graphics card and
  GPU download, speech model download (Turbo on a ready GPU, Small on the CPU), microphone check, optional Ollama
  model, shortcuts. Errors are sentences with *Try again*.
- **English interface** with `[ui] language` (`auto` follows the system); all texts come from message catalogs.
- **Dictation languages:** German, English, French, Spanish, Italian, Dutch, Polish, Portuguese and automatic
  detection, each with its own Whisper and cleanup instructions. German is unchanged word for word.
- **Settings:** change the hotkeys by pressing them (reserved, taken and conflicting combinations are refused),
  edit the glossary, download a missing Ollama model, turn the update notice on or off.
- **Update notice:** at most once a day Hams asks `api.github.com` for the latest release and shows a dismissible
  hint. It never downloads anything; `[updates] check = false` turns it off.
- **Cleanup evaluation** `tools/cleanup_eval.py` and its results in `docs/evaluation.md`: WER before and after
  cleanup, content preservation and trap inputs, measured on the real product code paths.
- User guide, hardware page with measured GPU and CPU timings, troubleshooting, `--self-test --report`, winget
  manifest templates, `SECURITY.md`, `CONTRIBUTING.md`, issue and pull request templates.

### Changed
- **LLM cleanup runs at temperature 0 and its answer is checked before pasting.** Answers that repeat the
  instructions, change digits, grow far beyond the dictation or drop most dictated words fall back to the raw
  transcript. Measured on synthetic speech: WER after cleanup 13.32 → 12.12 %, outputs flagged for a changed meaning
  16 → 6 of 378, trap inputs passed 20 → 26 of 27, same latency. `[ollama] cleanup_temperature` sets it.
- **Ollama is optional and its absence is calm:** cleanup is switched off when Ollama isn't there, a missing
  service gives one neutral hint, and dictation never waits on it.
- Starting Hams again brings the running window to the front. The prompt mode is called *Ask AI*.
- **Renamed from the working title *Wisper*:** package `hams`, user data in `%APPDATA%\Hams` and
  `%LOCALAPPDATA%\Hams` (Linux `~/.config/hams`, `~/.local/share/hams`). An old `Wisper` folder is copied once and
  never deleted; old and new versions never run at the same time. Logs and transcripts left the package folder.
- Helper scripts moved to `scripts/` with English names; `linux/setup-system.sh` speaks English and installs the
  NVIDIA driver only with `--with-nvidia-driver`. README ordered for users; the configuration reference moved to the
  user guide. Dependencies updated (ctranslate2 4.8.5 among them, checked on the GPU).

### Fixed
- Loading the model at start while switching models (Retry, the setup assistant, Settings) could leave the wrong
  model loaded with the UI showing another one. All loads now go through one request path with a generation number.
- A config value of the wrong type (for example `timeout_cleanup = "30s"`) stopped Hams from starting, and
  `check = "false"` counted as true. Every value is now read with a type and range check and falls back to the
  default with a warning.
- A section header with a comment (`[hotkeys] # mine`) made saving append a duplicate table, after which all
  settings were reset. Saves are now checked with a TOML parser before writing; an unreadable file is kept, backed up
  and reported, never overwritten.
- Worker threads (hotkeys, tray, downloads, Ollama checks) no longer call Tk directly; a queue on the Tk thread
  takes their callbacks, which also removes a 2-second freeze when hotkeys were re-registered.
- GPU install errors (full disk, no write access) are reported as sentences instead of tracebacks; an Ollama answer
  of the wrong shape no longer leaves the assistant on "checking".
- The packaged app now includes the English glossary template.

## [1.0.0] – 2026-11-12

First public release as a standalone repository. Earlier development took place inside a private monorepo; its
history for Hams is preserved here.

### Added
- **Glossary** (`glossary.py`, `glossar.default.toml`): words are passed to Whisper as hotwords, fixed mishearings
  are corrected after transcription, and the LLM cleanup is told to keep those spellings. Changes apply without a
  restart.
- **Settings launcher** for Windows (`launch_hams.cs`, built with `build_launcher.cmd`): opens the settings of the
  running instance, or starts Hams with the settings window.
- Linux: native KDE title bar, `SIGUSR1` brings the window to the front (`linux/hams-zeigen.sh`), a soft chime
  instead of a beep, and mouse-wheel scrolling in the settings.
- Reproducible WER and latency benchmark `tools/wer_messung.py`.
- CI on Windows and Linux (tests with an 85 % coverage gate, ruff, `pip-audit`, package build) and a gitleaks
  secret scan.
- English README, plus `docs/architecture.md` and `docs/evaluation.md` with the measurements.

### Changed
- The level meter is logarithmic (dBFS). Speech from half a metre away was barely visible on the old linear scale.
- Windows: cuBLAS and cuDNN are preloaded from the NVIDIA wheels, so the first GPU transcription no longer fails
  without `torch`.
- `main()` was split into smaller functions (complexity limit 10).
- The distribution is now named `hams`, with a `hams` command; `wisper` stays as an alias.
- Dependencies were updated to versions without known vulnerabilities (certifi, filelock, fsspec, Pillow).

## [0.2.0] – 2026-09-28

### Added
- Linux support for Kubuntu / KDE Plasma on Wayland: hotkeys via the XDG Desktop Portal, a `uinput` virtual
  keyboard, a systemd user service.
- Hash-locked dependencies (`requirements.txt`, `requirements-dev.txt`), checked with `pip-audit`.
- Tests for the running application (start, dictation, settings window): more than 1,500 tests, 91 % coverage.
- Validation of the settings (`config_validation.py`), with warnings in the log.

### Changed
- `main.py` (≈3,400 lines) and `ui_kit.py` were split into modules (`app`, `recording`, `transcription`,
  `whisper_model`, `settings_*`, `ui_kit/…`); no function exceeds complexity 10.
- Hotkeys use `RegisterHotKey` instead of a keyboard hook and now survive standby.
- The cleanup prompt is stricter against over-correction.
- Logging goes to a file from DEBUG and to the console from WARNING.

### Security
- Dictations travel over plain HTTP only to the local machine; a remote Ollama URL must use HTTPS.
- The log records text lengths, never the dictated text.

## [0.1.0] – 2026-09-08

The version the original measurements were taken with.

### Added
- Floating always-on-top window and a tray icon with status colours.
- Global hotkeys: Ctrl+Shift+Space for dictation, Ctrl+Shift+Alt+Space for prompt mode.
- Recording with a level meter and start/stop sounds.
- faster-whisper on CUDA, Ollama for cleanup and prompt answers.
- Paste via the clipboard, a dictation history in the tray menu, and autostart.
- A documented `config.toml`.
