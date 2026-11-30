#!/usr/bin/env python3
from __future__ import annotations
import csv
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dsp.analyzer import AudioAnalyzer
from dsp.filter import ResonanceFilter

THESIS_DIR = ROOT / "thesis"
IMAGES_DIR = THESIS_DIR / "images"
DATA_DIR = THESIS_DIR / "data"

IMAGES_DIR.mkdir(exist_ok=True, parents=True)
DATA_DIR.mkdir(exist_ok=True, parents=True)


def synthesize_resonant_signal(sample_rate: int = 48000, duration: float = 0.5) -> np.ndarray:
    t = np.arange(int(sample_rate * duration), dtype=np.float64) / sample_rate
    signal = 0.7 * np.sin(2 * np.pi * 2200 * t)
    signal += 0.25 * np.sin(2 * np.pi * 1200 * t)
    signal += 1.9 * np.sin(2 * np.pi * 2203 * t)
    signal += 0.04 * np.random.default_rng(7).normal(size=len(t))
    return signal.astype(np.float32)


def evaluate_peak_for_config(signal, window_type: str, nperseg: int, hop_size_ratio: float, prominence_threshold: float = 2.0) -> dict:
    analyzer = AudioAnalyzer()
    analyzer.audio_data = signal.astype(np.float64)
    analyzer.sample_rate = 48000

    spectrum = analyzer.get_spectrum(
        prominence_threshold=prominence_threshold,
        nperseg=nperseg,
        window_type=window_type,
        hop_size_ratio=hop_size_ratio,
        dynamic_threshold_db=6.0,
    )

    if not spectrum["peaks"]:
        return {
            "window": window_type,
            "nperseg": nperseg,
            "hop_size": hop_size_ratio,
            "prominence": prominence_threshold,
            "peak_count": 0,
            "detected_peak_hz": 0.0,
            "frequency_error_hz": 0.0,
            "peak_magnitude_db": 0.0,
            "threshold_db": spectrum["threshold_db"],
            "rms_reduction_pct": 0.0,
            "phase_shift_deg": 0.0,
        }

    dominant_peak = max(spectrum["peaks"], key=lambda peak: peak["magnitude"])
    ground_truth_hz = 2203.125
    freq_error = abs(float(dominant_peak["frequency"]) - ground_truth_hz)

    filter_obj = ResonanceFilter(48000)
    filtered = filter_obj.apply_notch_filters(
        signal,
        [dominant_peak],
        q_factor=30.0,
        attenuation_db=12.0,
    )
    rms_before = float(np.sqrt(np.mean(signal ** 2)))
    rms_after = float(np.sqrt(np.mean(filtered ** 2)))
    reduction_pct = (1.0 - (rms_after / rms_before)) * 100.0 if rms_before > 0 else 0.0

    lag = np.argmax(np.correlate(filtered, signal, mode="full")) - (len(signal) - 1)
    delay_seconds = lag / 48000.0
    phase_shift_deg = abs((2 * np.pi * ground_truth_hz * delay_seconds) * 180.0 / np.pi)

    return {
        "window": window_type,
        "nperseg": nperseg,
        "hop_size": hop_size_ratio,
        "prominence": prominence_threshold,
        "peak_count": len(spectrum["peaks"]),
        "detected_peak_hz": round(float(dominant_peak["frequency"]), 2),
        "frequency_error_hz": round(freq_error, 2),
        "peak_magnitude_db": round(float(dominant_peak["magnitude"]), 2),
        "threshold_db": round(float(spectrum["threshold_db"]), 2),
        "rms_reduction_pct": round(reduction_pct, 2),
        "phase_shift_deg": round(float(phase_shift_deg), 2),
    }


def evaluate_attenuation(attenuation_db: float) -> dict:
    signal = synthesize_resonant_signal()
    analyzer = AudioAnalyzer()
    analyzer.audio_data = signal.astype(np.float64)
    analyzer.sample_rate = 48000

    spectrum = analyzer.get_spectrum(
        prominence_threshold=2.0,
        nperseg=2048,
        window_type="hann",
        hop_size_ratio=0.5,
        dynamic_threshold_db=6.0,
    )

    if not spectrum["peaks"]:
        raise ValueError("Brak pików w widmie dla sygnału testowego.")

    dominant_peak = max(spectrum["peaks"], key=lambda peak: peak["magnitude"])
    filter_obj = ResonanceFilter(48000)
    filtered = filter_obj.apply_notch_filters(
        signal,
        [dominant_peak],
        q_factor=30.0,
        attenuation_db=attenuation_db,
    )

    rms_before = float(np.sqrt(np.mean(signal ** 2)))
    rms_after = float(np.sqrt(np.mean(filtered ** 2)))
    reduction_pct = (1.0 - (rms_after / rms_before)) * 100.0 if rms_before > 0 else 0.0

    return {
        "attenuation_db": round(float(attenuation_db), 2),
        "detected_peak_hz": round(float(dominant_peak["frequency"]), 2),
        "peak_magnitude_db": round(float(dominant_peak["magnitude"]), 2),
        "q_factor": 30.0,
        "rms_before": round(rms_before, 6),
        "rms_after": round(rms_after, 6),
        "reduction_pct": round(reduction_pct, 2),
    }


def export_csv(results: list[dict], path: Path, fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        writer.writerows(results)


def plot_summary(results: list[dict], path: Path, title: str, xlabel: str, ylabel: str, x_key: str, y_key: str, xticks=None) -> None:
    x_values = [row[x_key] for row in results]
    y_values = [row[y_key] for row in results]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(x_values, y_values, marker="o", linewidth=2.5, color="#1d4ed8")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, linestyle="--", alpha=0.3)
    if xticks is not None:
        ax.set_xticks(xticks)
    if y_key.endswith("pct") or y_key == "reduction_pct":
        ax.set_ylim(0, 110)

    for x, y in zip(x_values, y_values):
        label = f"{y:.1f}%" if y_key == "reduction_pct" else f"{y:.1f}"
        ax.text(x, y + 2 if y_key == "reduction_pct" else y + 0.5, label, ha="center", va="bottom")

    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_window_summary(results: list[dict], path: Path) -> None:
    window_order = ["hann", "hamming", "blackman", "boxcar"]
    window_labels = {
        "hann": "Hann",
        "hamming": "Hamming",
        "blackman": "Blackman",
        "boxcar": "Prostokątne",
    }
    summary = []
    for window in window_order:
        subset = [row for row in results if row["window"] == window]
        if subset:
            best = max(subset, key=lambda row: row["rms_reduction_pct"])
            summary.append({
                "window": window,
                "rms_reduction_pct": best["rms_reduction_pct"],
                "frequency_error_hz": best["frequency_error_hz"],
            })

    fig, ax = plt.subplots(figsize=(9, 5))
    labels = [window_labels.get(row["window"], row["window"]) for row in summary]
    values = [row["rms_reduction_pct"] for row in summary]
    ax.bar(labels, values, color="#0ea5e9")
    ax.set_title("Wpływ typu okna na redukcję RMS")
    ax.set_xlabel("Typ okna")
    ax.set_ylabel("Redukcja RMS [%]")
    ax.set_ylim(90, 100)
    ax.grid(True, axis="y", linestyle="--", alpha=0.3)

    for x, y in zip(labels, values):
        ax.text(x, y + 0.2, f"{y:.2f}%", ha="center", va="bottom")

    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    signal = synthesize_resonant_signal()
    window_rows = []
    for window_type in ["hann", "hamming", "blackman", "boxcar"]:
        for nperseg in [1024, 2048, 4096]:
            for hop_size_ratio in [0.25, 0.5, 0.75]:
                row = evaluate_peak_for_config(signal, window_type, nperseg, hop_size_ratio, prominence_threshold=2.0)
                window_rows.append(row)

    threshold_rows = []
    for prominence in [1.0, 2.0, 3.0, 5.0, 8.0, 12.0]:
        row = evaluate_peak_for_config(signal, "hann", 2048, 0.5, prominence_threshold=prominence)
        threshold_rows.append(row)

    attenuation_levels = [3, 6, 9, 12, 18, 24]
    attenuation_rows = [evaluate_attenuation(level) for level in attenuation_levels]

    window_csv = DATA_DIR / "window_analysis.csv"
    threshold_csv = DATA_DIR / "threshold_analysis.csv"
    attenuation_csv = DATA_DIR / "experimental_results.csv"

    export_csv(window_rows, window_csv, [
        "window", "nperseg", "hop_size", "prominence", "peak_count", "detected_peak_hz",
        "frequency_error_hz", "peak_magnitude_db", "threshold_db", "rms_reduction_pct", "phase_shift_deg"
    ])
    export_csv(threshold_rows, threshold_csv, [
        "window", "nperseg", "hop_size", "prominence", "peak_count", "detected_peak_hz",
        "frequency_error_hz", "peak_magnitude_db", "threshold_db", "rms_reduction_pct", "phase_shift_deg"
    ])
    export_csv(attenuation_rows, attenuation_csv, [
        "attenuation_db", "detected_peak_hz", "peak_magnitude_db", "q_factor",
        "rms_before", "rms_after", "reduction_pct"
    ])

    plot_window_summary(window_rows, IMAGES_DIR / "window_comparison_summary.png")
    plot_summary(
        threshold_rows,
        IMAGES_DIR / "threshold_sensitivity_summary.png",
        "Wpływ progu prominence na liczbę wykrytych pików",
        "Próg prominence",
        "Liczba pików",
        "prominence",
        "peak_count",
        xticks=[1.0, 2.0, 3.0, 5.0, 8.0, 12.0],
    )
    plot_summary(
        attenuation_rows,
        IMAGES_DIR / "attenuation_reduction_summary.png",
        "Wpływ poziomu tłumienia notch na redukcję energii sygnału",
        "Poziom tłumienia [dB]",
        "Redukcja RMS [%]",
        "attenuation_db",
        "reduction_pct",
        xticks=[3, 6, 9, 12, 18, 24],
    )

    print(f"CSV okien zapisane do: {window_csv}")
    print(f"CSV progów zapisane do: {threshold_csv}")
    print(f"CSV tłumienia zapisane do: {attenuation_csv}")
    print("Wykresy zapisane do katalogu thesis/images")

    for row in attenuation_rows:
        print(row)


if __name__ == "__main__":
    main()
