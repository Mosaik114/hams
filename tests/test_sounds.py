"""Die Signaltöne: zwei eingebaute, bis zu drei eigene, gekürzt auf drei Sekunden; Auswahl in den Einstellungen."""

import wave

import numpy as np
import pytest

from hams import sounds
from hams.config import CFG


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """The user's own tones in a throw-away folder."""
    target = tmp_path / "sounds"
    monkeypatch.setattr(sounds, "sounds_dir", lambda: target)
    return target


def _dominant_hz(samples: np.ndarray, rate: int = sounds.RATE) -> float:
    spectrum = np.abs(np.fft.rfft(samples))
    return float(np.fft.rfftfreq(len(samples), 1 / rate)[spectrum.argmax()])


def _tone_file(path, seconds, *, rate=48_000, channels=2, lead=0.0, freq=523.25):
    """A WAV as other programs write it: another rate, stereo, maybe with silence before the tone."""
    t = np.arange(int(rate * seconds)) / rate
    tone = 0.8 * np.sin(2 * np.pi * freq * t)
    tone = np.concatenate([np.zeros(int(rate * lead)), tone])
    data = np.repeat((tone * 32767).astype("<i2")[:, None], channels, axis=1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(data.tobytes())
    return path


class TestBuiltIn:
    def test_the_soft_tone_is_quiet_and_without_a_click(self):
        for event in sounds.EVENTS:
            tone = sounds.chime(event)
            assert tone.dtype == np.float32
            assert abs(float(np.abs(tone).max()) - sounds.CHIME_VOLUME) < 1e-6
            assert abs(tone[0]) < 1e-3 and abs(tone[-1]) < 1e-3

    def test_soft_rises_at_the_start_and_falls_at_the_end(self):
        gap = int(sounds.RATE * sounds.CHIME_GAP)
        for event, rising in ((sounds.START, True), (sounds.STOP, False)):
            tone = sounds.chime(event)
            first, second = _dominant_hz(tone[:gap]), _dominant_hz(tone[gap + gap // 2 :])
            assert (second > first) is rising

    def test_classic_keeps_its_pitch_but_is_no_longer_loud(self):
        start, stop = sounds.classic(sounds.START), sounds.classic(sounds.STOP)
        assert abs(_dominant_hz(start) - 880) < 20 and abs(_dominant_hz(stop) - 220) < 20
        assert float(np.abs(start).max()) <= 0.2
        assert abs(start[0]) < 1e-3 and abs(start[-1]) < 1e-3

    def test_built_in_tones_are_rendered_once_as_files(self, folder):
        path = sounds.file_for(sounds.CLASSIC, sounds.STOP)
        samples, rate = sounds.read_wav(path)
        assert rate == sounds.RATE and abs(_dominant_hz(samples) - 220) < 20
        assert sounds.file_for(sounds.CLASSIC, sounds.STOP) == path


class TestOwnSounds:
    def test_a_long_file_is_cut_to_three_seconds_without_its_silent_start(self, folder, tmp_path):
        source = _tone_file(tmp_path / "Gong lang.wav", 5.0, lead=1.0)
        added = sounds.add(source)
        assert added == sounds.Added("custom:Gong lang", "Gong lang", True)
        samples, rate = sounds.read_wav(sounds.custom_path("Gong lang"))
        assert rate == sounds.RATE
        assert len(samples) == int(sounds.RATE * sounds.MAX_SECONDS)
        assert float(np.abs(samples[: int(sounds.RATE * 0.05)]).max()) > 0.1, "the silent second is gone"
        assert abs(samples[-1]) < 1e-3, "faded out, no click"
        assert float(np.abs(samples).max()) <= sounds.CUSTOM_PEAK + 1e-3

    def test_a_short_file_keeps_its_length(self, folder, tmp_path):
        added = sounds.add(_tone_file(tmp_path / "kurz.wav", 0.5, rate=sounds.RATE, channels=1))
        assert not added.shortened
        samples, _rate = sounds.read_wav(sounds.custom_path("kurz"))
        assert abs(len(samples) / sounds.RATE - 0.5) < 0.02

    def test_other_formats_are_read_too(self, folder, tmp_path):
        av = pytest.importorskip("av")
        path = tmp_path / "Klang.flac"
        with av.open(str(path), "w") as container:
            stream = container.add_stream("flac", rate=sounds.RATE)
            stream.layout = "mono"
            t = np.arange(sounds.RATE) / sounds.RATE
            frame = av.AudioFrame.from_ndarray(
                (0.5 * np.sin(2 * np.pi * 440 * t) * 32767).astype("<i2")[None, :], format="s16", layout="mono"
            )
            frame.sample_rate = sounds.RATE
            for packet in stream.encode(frame):
                container.mux(packet)
            for packet in stream.encode(None):
                container.mux(packet)
        sounds.add(path)
        samples, _rate = sounds.read_wav(sounds.custom_path("Klang"))
        assert abs(_dominant_hz(samples) - 440) < 10

    def test_at_most_three_and_removing_one_makes_room(self, folder, tmp_path):
        source = _tone_file(tmp_path / "Ton.wav", 0.3)
        names = [sounds.add(source).name for _ in range(sounds.MAX_CUSTOM)]
        assert names == ["Ton", "Ton 2", "Ton 3"]
        with pytest.raises(sounds.SoundError) as refused:
            sounds.add(source)
        assert refused.value.reason == "limit"
        assert sounds.remove("Ton 2")
        assert sounds.custom_sounds() == ["Ton", "Ton 3"]
        assert sounds.add(source).name == "Ton 2"

    def test_unreadable_and_silent_files_are_refused(self, folder, tmp_path):
        text = tmp_path / "notiz.mp3"
        text.write_text("kein Ton", encoding="utf-8")
        with pytest.raises(sounds.SoundError) as unreadable:
            sounds.add(text)
        assert unreadable.value.reason == "unreadable"
        silent = tmp_path / "still.wav"
        with wave.open(str(silent), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(sounds.RATE)
            out.writeframes(bytes(2 * sounds.RATE))
        with pytest.raises(sounds.SoundError) as quiet:
            sounds.add(silent)
        assert quiet.value.reason == "silent"
        assert sounds.custom_sounds() == []

    def test_names_never_break_a_file_name(self, folder, tmp_path):
        assert sounds.safe_name('a<b>:c"/d\\e|f?g*h.') == "abcdefgh"
        assert sounds.add(_tone_file(tmp_path / "...wav", 0.2)).name == "sound"


class TestChoice:
    def test_unknown_settings_and_missing_files_play_the_default(self, folder, tmp_path):
        assert sounds.normalise("laut") == sounds.DEFAULT
        assert sounds.normalise("custom:../böse") == sounds.DEFAULT
        assert sounds.resolve("custom:weg") == sounds.DEFAULT
        sounds.add(_tone_file(tmp_path / "da.wav", 0.2))
        assert sounds.resolve("custom:da") == "custom:da"
        assert sounds.file_for("custom:da", sounds.START) == sounds.custom_path("da")

    def test_the_config_reports_a_wrong_tone(self, monkeypatch):
        from hams import config as config_mod
        from hams.config_validation import SectionReader

        warnings = []
        reader = SectionReader({"ui": {"sound_start": "laut", "sound_stop": "classic"}}, "ui", warnings.append)
        assert config_mod._clean_sound(reader, "sound_start", "soft") == "soft"
        assert config_mod._clean_sound(reader, "sound_stop", "soft") == "classic"
        assert len(warnings) == 1 and "sound_start" in warnings[0]

    def test_recording_plays_the_chosen_tones(self, live_app, hams, monkeypatch):
        monkeypatch.setattr(CFG, "sound_start", "classic")
        monkeypatch.setattr(CFG, "sound_stop", "custom:Gong")
        live_app._beep(sounds.START)
        live_app._beep(sounds.STOP)
        assert hams.beeps == [("classic", "start"), ("custom:Gong", "stop")]
        monkeypatch.setattr(CFG, "sound_feedback", False)
        live_app._beep(sounds.START)
        assert len(hams.beeps) == 2


class TestSettings:
    def _general(self, live_app):
        live_app._open_settings()
        live_app.root.update()
        return live_app.settings_win.general

    def test_choosing_a_tone_stores_it_and_plays_it(self, live_app, hams, folder, monkeypatch):
        monkeypatch.setattr(CFG, "sound_start", "soft")
        general = self._general(live_app)
        select = general.select_sound[sounds.START]
        assert [option.label for option in select.options] == ["Sanft", "Klassisch"]
        select.set_value("classic", notify=True)
        assert CFG.sound_start == "classic"
        assert ("ui", "sound_start", "classic") in hams.saved
        assert hams.beeps[-1] == ("classic", "start")

    def test_adding_and_removing_own_tones(self, live_app, hams, folder, tmp_path, monkeypatch):
        general = self._general(live_app)
        assert not general.select_remove_sound.winfo_manager(), "nothing to remove yet"
        asked = []
        source = _tone_file(tmp_path / "Glocke.wav", 4.0)
        monkeypatch.setattr(general, "choose_sound_file", lambda **kw: asked.append(kw) or str(source))
        general.sounds_add_button._invoke()
        assert asked[0]["title"] == "Ton auswählen"
        assert general.row_sounds.sub_text == "„Glocke“ hinzugefügt und auf 3 Sekunden gekürzt."
        assert hams.beeps[-1] == ("custom:Glocke", "start")
        labels = [option.label for option in general.select_sound[sounds.STOP].options]
        assert labels == ["Sanft", "Klassisch", "Glocke"]
        general.select_sound[sounds.STOP].set_value("custom:Glocke", notify=True)
        assert CFG.sound_stop == "custom:Glocke"

        for _ in range(2):
            general.add_sound()
        assert not general.sounds_add_button.enabled, "three is the limit"
        general.add_sound()
        assert general.row_sounds.sub_text == "Schon drei eigene Töne. Entferne zuerst einen."

        general.select_remove_sound.set_value("Glocke", notify=True)
        assert general.row_sounds.sub_text == "„Glocke“ entfernt."
        assert "Glocke" not in sounds.custom_sounds()
        assert CFG.sound_stop == sounds.DEFAULT, "a removed tone no longer plays"
        assert ("ui", "sound_stop", sounds.DEFAULT) in hams.saved
        assert general.sounds_add_button.enabled

    def test_a_cancelled_or_unreadable_choice_adds_nothing(self, live_app, folder, tmp_path, monkeypatch):
        general = self._general(live_app)
        monkeypatch.setattr(general, "choose_sound_file", lambda **kw: "")
        general.add_sound()
        broken = tmp_path / "kaputt.ogg"
        broken.write_bytes(b"\x00" * 64)
        monkeypatch.setattr(general, "choose_sound_file", lambda **kw: str(broken))
        general.add_sound()
        assert general.row_sounds.sub_text == "Diese Datei lässt sich nicht als Ton lesen."
        assert sounds.custom_sounds() == []

    def test_a_tone_whose_file_is_gone_shows_the_default(self, live_app, folder, monkeypatch):
        monkeypatch.setattr(CFG, "sound_start", "custom:verschwunden")
        general = self._general(live_app)
        assert general.select_sound[sounds.START].value == sounds.DEFAULT
