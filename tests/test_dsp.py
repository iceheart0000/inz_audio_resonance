import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app, analyzer as app_analyzer
from dsp.analyzer import AudioAnalyzer
from dsp.filter import ResonanceFilter


def _write_temp_wav(tmp_path, frequency_hz=2000.0, sample_rate=48000, duration=0.5):
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    signal = 0.5 * np.sin(2 * np.pi * frequency_hz * t)
    signal += 0.05 * np.sin(2 * np.pi * 1200 * t)
    path = tmp_path / "test.wav"
    import soundfile as sf
    sf.write(path, signal.astype(np.float32), sample_rate)
    return path


def test_analyzer_returns_peak_metadata(tmp_path):
    path = _write_temp_wav(tmp_path)
    analyzer = AudioAnalyzer()
    analyzer.load_file(str(path))

    result = analyzer.get_spectrum(
        prominence_threshold=3.0,
        nperseg=2048,
        window_type='hann',
        hop_size_ratio=0.5,
    )

    assert result["peaks"]
    assert all("frequency" in peak for peak in result["peaks"])
    assert all("magnitude" in peak for peak in result["peaks"])
    assert all("quality_factor" in peak for peak in result["peaks"])


def test_load_sample_endpoint_loads_default_project_audio():
    response = app.test_client().get("/api/load_sample")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["status"] == "success"
    assert payload["metadata"]["filename"] == "test_guitar.wav"


def test_filter_reduces_peak_energy(tmp_path):
    path = _write_temp_wav(tmp_path, frequency_hz=2200.0)
    analyzer = AudioAnalyzer()
    analyzer.load_file(str(path))
    result = analyzer.get_spectrum(prominence_threshold=2.0, nperseg=2048, window_type='hann', hop_size_ratio=0.5)
    peaks = result["peaks"]
    peak = max(peaks, key=lambda p: p["magnitude"])

    filter_obj = ResonanceFilter(analyzer.sample_rate)
    filtered = filter_obj.apply_notch_filters(
        analyzer.audio_data,
        [{"frequency": peak["frequency"], "magnitude": peak["magnitude"]}],
        q_factor=30.0,
        attenuation_db=20.0,
    )

    original_rms = float(np.sqrt(np.mean(analyzer.audio_data ** 2)))
    filtered_rms = float(np.sqrt(np.mean(filtered ** 2)))
    assert filtered_rms < original_rms


def test_filter_response_contains_cumulative_curve():
    frequencies = np.linspace(20, 20000, 200)
    filter_obj = ResonanceFilter(48000)
    response = filter_obj.get_filter_response(
        frequencies,
        [{"frequency": 2000.0, "magnitude": 0.0}, {"frequency": 4000.0, "magnitude": 0.0}],
        q_factor=30.0,
        attenuation_db=12.0,
    )

    assert len(response) == len(frequencies)
    assert np.all(np.isfinite(response))


def test_get_spectrum_handles_short_signals_and_large_nperseg(tmp_path):
    path = _write_temp_wav(tmp_path, frequency_hz=1800.0, duration=0.02)
    analyzer = AudioAnalyzer()
    analyzer.load_file(str(path))

    result = analyzer.get_spectrum(
        prominence_threshold=2.0,
        nperseg=8192,
        window_type='hann',
        hop_size_ratio=0.5,
    )

    assert result["frequencies"]
    assert len(result["magnitudes"]) == len(result["frequencies"])
    assert "peaks" in result


def test_filter_and_save_uses_selected_spectrum_settings(tmp_path, monkeypatch):
    path = _write_temp_wav(tmp_path, frequency_hz=2200.0, duration=0.1)
    app_analyzer.load_file(str(path))

    captured = {}

    def fake_get_spectrum(*args, **kwargs):
        captured.update(kwargs)
        return {"peaks": [{"frequency": 2200.0, "magnitude": 0.0, "quality_factor": 30.0}]}

    monkeypatch.setattr(app_analyzer, "get_spectrum", fake_get_spectrum)

    class DummyWindow:
        def create_file_dialog(self, *args, **kwargs):
            return [str(tmp_path / "filtered.wav")]

    monkeypatch.setattr("app.webview.windows", [DummyWindow()])

    response = app.test_client().get(
        "/api/filter_and_save?prominence=10&q=30&attenuation_db=12&dynamic_threshold_db=6&nperseg=2048&window=hamming"
    )

    payload = response.get_json()
    assert response.status_code == 200
    assert payload["status"] == "success"
    assert captured["nperseg"] == 2048
    assert captured["window_type"] == "hamming"
    assert "metrics" in payload
    assert "reduction_percent" in payload["metrics"]


def test_filter_and_save_returns_effectiveness_metrics(tmp_path, monkeypatch):
    path = _write_temp_wav(tmp_path, frequency_hz=2200.0, duration=0.1)
    app_analyzer.load_file(str(path))

    monkeypatch.setattr(
        app_analyzer,
        "get_spectrum",
        lambda *args, **kwargs: {"peaks": [{"frequency": 2200.0, "magnitude": 0.0, "quality_factor": 30.0}]},
    )

    class DummyWindow:
        def create_file_dialog(self, *args, **kwargs):
            return [str(tmp_path / "filtered.wav")]

    monkeypatch.setattr("app.webview.windows", [DummyWindow()])

    response = app.test_client().get(
        "/api/filter_and_save?prominence=10&q=30&attenuation_db=20&dynamic_threshold_db=6"
    )

    payload = response.get_json()
    assert response.status_code == 200
    assert payload["status"] == "success"
    assert payload["metrics"]["original_rms"] > 0
    assert payload["metrics"]["filtered_rms"] >= 0
    assert payload["metrics"]["reduction_percent"] >= 0
