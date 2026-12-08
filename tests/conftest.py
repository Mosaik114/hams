"""Pytest configuration and fixtures."""

import atexit
import contextlib
import gc
import os
import shutil
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace

import pytest

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Die Testsuite darf die persoenliche Konfiguration des Nutzers weder lesen
# noch beschreiben. `HAMS_CONFIG` muss stehen, *bevor* hams.config importiert
# wird — conftest laeuft vor den Testmodulen, deshalb hier auf Modulebene.
_config_dir = tempfile.mkdtemp(prefix="hams-tests-")
_config_file = Path(_config_dir) / "config.toml"
_template = project_root / "hams" / "config.default.toml"
if _template.exists():
    shutil.copy2(_template, _config_file)
os.environ["HAMS_CONFIG"] = str(_config_file)

# Aus demselben Grund das Log: sonst schreibt jeder Testlauf seine Eintraege
# in hams/logs/hams.log, zwischen die echten des Nutzers. Das ist die
# Aufzeichnung, aus der spaeter ein Fehler rekonstruiert wird - sie darf
# keine Zeitstempel aus pytest-Temporaerverzeichnissen enthalten.
_log_dir = tempfile.mkdtemp(prefix="hams-tests-logs-")
os.environ["HAMS_LOG_DIR"] = _log_dir

# Und die uebrigen Laufzeitdaten (Transkripte, heruntergeladene GPU-Bibliotheken,
# siehe hams/app_paths.py): nie der echte Ordner %LOCALAPPDATA%\Hams.
_data_dir = tempfile.mkdtemp(prefix="hams-tests-data-")
os.environ["HAMS_DATA_DIR"] = _data_dir

atexit.register(shutil.rmtree, _config_dir, True)
atexit.register(shutil.rmtree, _log_dir, True)
atexit.register(shutil.rmtree, _data_dir, True)

# What the application does at start (log, settings, colour scheme), against the throw-away folders above.
from hams import bootstrap  # noqa: E402

bootstrap.load()

#: `ModelManager.needs_download` before `no_implicit_model_download` replaces it.
_REAL_NEEDS_DOWNLOAD = None


def force_focus(widget_window, root, wait_seconds: float = 0.5) -> bool:
    """Holt ein Fenster in den Vordergrund und wartet, bis der Fokus da ist.

    `focus_force()` allein genuegt nicht. Es *bittet* den Fenstermanager um
    den Vordergrund; ob und wann der ihn vergibt, entscheidet der. Und
    `root.update()` arbeitet nur die bereits vorliegenden Ereignisse ab — es
    wartet auf nichts.

    Ohne echten Fokus kommen Tastenereignisse nicht an und ein Popover
    schliesst sich sofort wieder. Gemessen scheiterte die Testsuite dadurch in
    1 von 5 vollstaendigen Laeufen, jedes Mal an einer anderen Stelle: einmal
    die Tastaturaktivierung eines Knopfes, einmal die Bedienung des
    Darstellungs-Selectors, einmal ein Popover, das gar nicht erst aufging.
    Das lag nie am geprueften Verhalten, immer an dieser Mechanik.

    Returns:
        True, wenn der Fokus innerhalb der Frist wirklich angekommen ist.
    """
    widget_window.focus_force()
    ende = time.monotonic() + wait_seconds
    while time.monotonic() < ende:
        root.update()
        if root.focus_displayof() is not None:
            return True
        time.sleep(0.01)
    root.update()
    return False


@pytest.fixture(autouse=True)
def ui_language():
    """Die Oberflaeche spricht in den Tests Deutsch, unabhaengig vom System.

    Viele Tests pruefen sichtbare Texte woertlich. Ohne feste Sprache hinge ihr
    Ergebnis an der Systemsprache des Rechners (der CI-Runner ist englisch).
    Englische Texte pruefen `test_i18n.py` und die Tests, die die Sprache
    ausdruecklich umstellen; danach gilt wieder Deutsch.
    """
    from hams import i18n

    i18n.set_language("de")
    yield "de"
    i18n.set_language("de")


@pytest.fixture(autouse=True)
def dictation_language(monkeypatch):
    """Diktiert wird in den Tests Deutsch, unabhaengig von der Systemsprache.

    Ohne Eintrag in der Konfiguration folgt die Diktiersprache der Oberflaeche und damit dem System (der
    CI-Runner ist englisch). Andere Sprachen pruefen `test_dictation_language.py` ausdruecklich.
    """
    from hams.config import CFG

    monkeypatch.setattr(CFG, "transcription_language", "de")
    return "de"


@pytest.fixture
def english(ui_language):
    """Schaltet die Oberflaeche fuer einen Test auf Englisch."""
    from hams import i18n

    i18n.set_language("en")
    return "en"


@pytest.fixture(autouse=True)
def no_implicit_model_download(monkeypatch):
    """No test starts a real model download: by default every model counts as cached.

    Loading an uncached model goes through the download (see `ModelManager.load_or_download`), and
    the real cache differs from machine to machine. Tests of that path use `model_cache_check`.
    """
    from hams.whisper_model import ModelManager

    global _REAL_NEEDS_DOWNLOAD
    _REAL_NEEDS_DOWNLOAD = ModelManager.__dict__["needs_download"]
    monkeypatch.setattr(ModelManager, "needs_download", staticmethod(lambda model_id: False))


@pytest.fixture(autouse=True)
def no_repair_in_the_real_cache(monkeypatch, tmp_path_factory):
    """The download repairs leftovers in the model cache (`models.remove_partial_downloads`): never in the real one.

    Only the cache root of that repair (and of the space check) moves; loading a model still reads the real cache,
    so no test downloads one.
    """
    from hams import models as whisper_models

    root = tmp_path_factory.mktemp("hub-cache")
    monkeypatch.setattr(whisper_models, "cache_root", lambda: root)


@pytest.fixture(autouse=True)
def hub_links_untouched(monkeypatch):
    """`prepare_cache` switches the hub's links off for the whole process and runs once: per test, from scratch."""
    from hams import models as whisper_models
    from hams import test_instance

    monkeypatch.setattr(whisper_models, "_LINKS_CHECKED", False)
    # `store_plain_files` also sets the hub's own switch for the process; and no test runs as a test instance
    monkeypatch.delenv("HF_HUB_DISABLE_SYMLINKS", raising=False)
    monkeypatch.delenv(test_instance.ENV, raising=False)
    try:
        from huggingface_hub import file_download
    except ImportError:  # pragma: no cover - the hub belongs to faster-whisper
        return
    monkeypatch.setattr(file_download, "are_symlinks_supported", file_download.are_symlinks_supported)


@pytest.fixture(autouse=True)
def no_waiting_for_a_new_download_attempt(monkeypatch):
    """A failed download tries again by itself after 5 and 20 s; tests of that set their own, short delays.

    Elsewhere a failure ends at once, as before the automatic attempts, so no test waits half a minute.
    """
    from hams import models as whisper_models

    monkeypatch.setattr(whisper_models.ModelDownloader, "RETRY_DELAYS", ())


@pytest.fixture(autouse=True)
def hub_client_untouched(monkeypatch):
    """`use_system_certificates` sets the hub's HTTP client for the whole process: per test, from scratch."""
    from hams import models as whisper_models

    monkeypatch.setattr(whisper_models, "_SYSTEM_CERTIFICATES", None)
    try:
        from huggingface_hub.utils import _http as hub_http
    except ImportError:  # pragma: no cover - the hub belongs to faster-whisper
        return
    monkeypatch.setattr(hub_http, "_GLOBAL_CLIENT_FACTORY", hub_http._GLOBAL_CLIENT_FACTORY)
    monkeypatch.setattr(hub_http, "_GLOBAL_CLIENT", hub_http._GLOBAL_CLIENT)


@pytest.fixture
def model_cache_check(monkeypatch):
    """The real check against the cache; `installed` is the set of cached models the test pretends."""
    from hams import models as whisper_models
    from hams.whisper_model import ModelManager

    installed: set = set()
    monkeypatch.setattr(whisper_models, "installed_whisper_models", lambda: set(installed))
    monkeypatch.setattr(ModelManager, "needs_download", _REAL_NEEDS_DOWNLOAD)
    return installed


@pytest.fixture(autouse=True)
def ollama_requests_through_urlopen(monkeypatch):
    """Requests to this machine skip the system proxy through an opener of their own (`ollama._DIRECT`). In the
    tests they go through `urllib.request.urlopen`, looked up at each request, so a test that replaces `urlopen`
    catches them as before and none reaches an Ollama running on the developer's machine. The proxy itself is
    checked in test_ollama_address.py with the real opener (`ollama.DIRECT_OPENER`)."""
    import urllib.request

    from hams import ollama

    def through_urlopen(request, timeout=None):
        return urllib.request.urlopen(request, timeout=timeout)  # noqa: S310 - whatever the test put there

    monkeypatch.setattr(ollama, "_DIRECT", SimpleNamespace(open=through_urlopen))


@pytest.fixture(autouse=True)
def keyboard_modality():
    """Every test starts as if the keyboard was used last; a simulated click in one test must not hide the
    focus edge in the next (`InputModality` is shared by the whole application)."""
    from hams.ui_kit.states import InputModality

    InputModality.keyboard = True
    yield
    InputModality.keyboard = True


@pytest.fixture(autouse=True)
def no_animation():
    """Animationen aus, ausser ein Test schaltet sie ausdruecklich ein.

    Sonst haengt jede Zustandspruefung davon ab, wie schnell die Maschine
    gerade ist: ein Toggle stuende mitten in der Bewegung, und die Farbe waere
    ein Zwischenwert. Die Animationen selbst pruefen `test_animation.py`.
    """
    import kit as _uk

    before = _uk.Animator.enabled
    _uk.Animator.enabled = False
    yield
    _uk.Animator.enabled = before


@pytest.fixture
def patch_everywhere(monkeypatch):
    """Ersetzt eine Funktion aus hams.config in jedem Modul, das sie importiert hat.

    Fuer Pruefungen der Art "nirgends wird gespeichert": ein Patch an nur
    einer Stelle liesse jeden anderen Aufrufer unbemerkt durch.
    """

    def patch(name, value):
        from hams import config

        original = getattr(config, name)
        for module in list(sys.modules.values()):
            if getattr(module, "__name__", "").startswith("hams") and getattr(module, name, None) is original:
                monkeypatch.setattr(module, name, value)

    return patch


@pytest.fixture
def hams(monkeypatch, patch_everywhere, tmp_path):
    """Alle Attrappen fuer die echte Anwendung, siehe tests/live_app.py."""
    from types import SimpleNamespace

    from live_app import FakeClipboard, FakeHotkeys, FakeKeyboard, FakeStream, FakeTray, fake_sounddevice
    from setup_fakes import InlineThread

    from hams import app as app_mod
    from hams import idle_release, update_notice
    from hams import ollama as ollama_api
    from hams import recording as recording_mod
    from hams import settings_status as status_mod
    from hams import sounds as sounds_mod
    from hams import transcription as transcription_mod
    from hams.app import FloatingTranscriberApp as App
    from hams.config import CFG

    fakes = SimpleNamespace(
        hotkeys=None,
        keyboard=FakeKeyboard(),
        clipboard=FakeClipboard(),
        dots=[],
        beeps=[],
        saved=[],
        loads=0,
        streams=FakeStream.opened,
        devices=[("Headset", "Headset (USB Audio)")],
        probe=ollama_api.OllamaState(False, error="aus"),
    )

    class Hotkeys(FakeHotkeys):
        def __init__(self):
            super().__init__()
            fakes.hotkeys = self

    class CursorLevel:
        """The level at the pointer without a window: notes what it would show (tests/test_cursor_level.py
        checks the real one)."""

        def __init__(self, root):
            self.state = "ready"
            self.refreshed = 0
            self.closed = False

        def follow_state(self, state):
            self.state = state
            fakes.dots.append((state, None))

        def set_level(self, level):
            fakes.dots.append((self.state, level))

        def refresh(self):
            self.refreshed += 1

        def close(self):
            self.closed = True

    def load(self):
        fakes.loads += 1

    FakeStream.opened.clear()
    FakeStream.fail_with = None
    FakeHotkeys.failing = set()
    FakeHotkeys.taken = set()
    snapshot = dict(vars(CFG))
    monkeypatch.setattr(app_mod, "SystemHotkeys", Hotkeys)
    monkeypatch.setattr(app_mod, "keyboard", fakes.keyboard)
    monkeypatch.setattr(transcription_mod, "keyboard", fakes.keyboard)
    monkeypatch.setattr(transcription_mod, "pyperclip", fakes.clipboard)
    monkeypatch.setattr(transcription_mod, "OUTPUT_DIR", tmp_path / "transkripte")
    monkeypatch.setattr(sounds_mod, "play", lambda key, event, wait=False: fakes.beeps.append((key, event)))
    monkeypatch.setattr(app_mod, "CursorLevel", CursorLevel)
    fakes.sd = fake_sounddevice()
    monkeypatch.setattr(recording_mod, "sd", fakes.sd)
    monkeypatch.setattr(status_mod, "ScanThread", InlineThread)
    monkeypatch.setattr(recording_mod, "resolve_mic_device", lambda raw: 7)
    monkeypatch.setattr(status_mod, "sd", fake_sounddevice())
    monkeypatch.setattr(status_mod, "resolve_mic_device", lambda raw: 7)
    monkeypatch.setattr(status_mod, "list_input_devices", lambda: list(fakes.devices))
    monkeypatch.setattr(ollama_api.OllamaClient, "probe", lambda client, timeout=None: fakes.probe)
    patch_everywhere("_persist_config_value", lambda *args: fakes.saved.append(args) or True)
    #: The real start of a model load, for the tests of that path (`hams.load_model(app)`).
    fakes.load_model = App._load_model_async
    monkeypatch.setattr(App, "_load_model_async", load)
    monkeypatch.setattr(transcription_mod.Pipeline, "warm_up_ollama_async", lambda self, prompt_mode=False: None)
    # No timer that parks the model or asks Ollama: test_idle_release.py drives the decisions itself.
    monkeypatch.setattr(idle_release.IdleRelease, "start", lambda self: None)
    # Never online: test_updates.py and test_update_notice.py check the update query with fakes.
    monkeypatch.setattr(update_notice.UpdateNotice, "start", lambda self: None)
    monkeypatch.setattr(App, "_setup_tray", lambda self: setattr(self, "tray_icon", FakeTray()))
    CFG.sound_feedback = True
    yield fakes
    for name, value in snapshot.items():
        setattr(CFG, name, value)


@pytest.fixture
def live_app(root, hams):
    """Die echte Anwendung in einem eigenen, versteckten Fenster."""
    import kit as _uk

    from hams.app import FloatingTranscriberApp as App

    theme = _uk.Theme.mode
    window = tk.Toplevel(root)
    app = App(window)
    _uk.Animator.enabled = False  # init_animations folgt dem System
    root.update()
    yield app
    app._shutting_down = True
    if app.settings_win is not None and app.settings_win.alive():
        app.settings_win.close()
    app._release_resources()
    app._cancel_position_job()
    with contextlib.suppress(tk.TclError):
        window.destroy()
    _uk.Theme.apply(theme)
    root.update()


@pytest.fixture(autouse=True)
def no_physical_mouse(monkeypatch):
    """Gestures in the tests are simulated: the real mouse button is never down, and the guard of a gesture
    (`WindowChrome._watch`) would end every simulated drag that lasts longer than its interval. Tests of the guard
    set the button state themselves."""
    from hams.ui_kit import window as window_module

    monkeypatch.setattr(window_module, "primary_button_down", lambda: None)


@pytest.fixture(scope="session")
def root():
    """Eine einzige Tk-Wurzel fuer die gesamte Testsitzung.

    Mehrere Wurzeln nacheinander im selben Prozess sind unter Tk unzuverlaessig
    und fuehren dazu, dass Tests je nach Reihenfolge uebersprungen werden.
    Deshalb genau eine, geteilt ueber alle Testdateien.
    """
    try:
        window = tk.Tk()
    except tk.TclError:  # pragma: no cover - nur auf headless-Systemen
        pytest.skip("Keine Anzeige verfuegbar")
    window.withdraw()
    # Tk laedt seine Tcl-Prozeduren erst bei Bedarf nach. tk_focusNext gehoert
    # dazu und fehlt sonst, je nachdem welche Tests vorher liefen.
    window.tk.eval("catch {tk_focusNext .}")
    # Schriftrollen bereitstellen, damit Controls unter Testbedingungen
    # dieselben Fonts benutzen wie im Programm.
    import kit as _uk

    _uk.init_scale(window)
    _uk.init_fonts(window)
    yield window
    with contextlib.suppress(tk.TclError):
        window.destroy()


@pytest.fixture(autouse=True)
def tk_garbage_dies_on_the_tk_thread():
    """Collects each test's garbage on the Tk thread, before a worker thread can trip over it.

    Windows, widgets and their callbacks form reference cycles, so their Tk photo images are freed only by the
    cyclic garbage collector - on whichever thread happens to allocate when it runs. On a worker thread each
    image's `__del__` calls Tk across threads, and without a running `mainloop` (tests only call `update`)
    `_tkinter` waits a full second for it and then gives up; Pillow's `PhotoImage` swallows the error. A pipeline
    thread that ran into the garbage of earlier Tk tests stood still for 30 s and more, and its queue test failed
    with "the pipeline did not finish". Collected here, on the Tk thread, every image is deleted at once.

    After every test, not only those that ask for `root`: a Pillow image needs no fixture to find the one Tk root.
    `pytest_collection_finish` freezes the heap of the imports, so a collection only looks at the test's objects.
    """
    yield
    gc.collect()


def pytest_collection_finish(session):
    """Moves everything the imports and the collection left alive out of the collector's way (`gc.freeze`).

    The collection after each test then only scans what tests created since, instead of the whole heap of numpy,
    faster-whisper and Tk modules every time.
    """
    gc.collect()
    gc.freeze()


@pytest.fixture(autouse=True, scope="module")
def release_image_caches():
    """Frees the rendered images after each test module.

    The whole suite runs in one process with one Tk root. The kit keeps rendered surfaces and icons as Tk photo
    images (`_img_cache`, `_icon_cache`); over 3,400 tests they and the windows around them used to pile up to
    about 9,500 GDI handles, close to the Windows limit of 10,000 per process, and late tests failed with "failed
    to create icon". Emptying the caches between modules lets Tk delete the images; a test only pays for
    rendering them again.
    """
    yield
    from hams.ui_kit.caches import _icon_cache, _img_cache

    _img_cache.clear()
    _icon_cache.clear()
