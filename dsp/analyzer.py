import soundfile as sf
import numpy as np
import scipy.signal as sig


class AudioAnalyzer:
    def __init__(self):
        self.audio_data = None
        self.sample_rate = 0
        self.filepath = None
        self.last_peaks = []

    def load_file(self, filepath):
        self.filepath = filepath
        data, fs = sf.read(filepath)

        if len(data.shape) > 1:
            data = np.mean(data, axis=1)

        self.audio_data = data.astype(np.float64)
        self.sample_rate = fs
        duration = len(data) / fs

        return {
            "filename": filepath.split('/')[-1],
            "sample_rate": fs,
            "duration": round(duration, 2),
            "samples": len(data)
        }

    def _estimate_quality_factor(self, magnitudes_db, frequencies, peak_index, min_bandwidth_hz=10):
        if peak_index <= 0 or peak_index >= len(magnitudes_db) - 1:
            return 1.0

        peak_mag = magnitudes_db[peak_index]
        half_level = peak_mag - 3.0

        left = peak_index
        while left > 0 and magnitudes_db[left] > half_level:
            left -= 1

        right = peak_index
        while right < len(magnitudes_db) - 1 and magnitudes_db[right] > half_level:
            right += 1

        bandwidth = max(frequencies[right] - frequencies[left], min_bandwidth_hz)
        center_frequency = frequencies[peak_index]
        return float(center_frequency / bandwidth) if center_frequency > 0 else 1.0

    def get_spectrum(self, prominence_threshold=10, nperseg=4096, window_type='hann', hop_size_ratio=0.5, dynamic_threshold_db=6.0):
        if self.audio_data is None:
            raise ValueError("Brak wczytanego pliku.")

        signal_length = len(self.audio_data)
        if signal_length == 0:
            raise ValueError("Plik audio jest pusty.")

        if nperseg <= 0:
            raise ValueError("nperseg musi być większe od zera.")

        effective_nperseg = max(1, min(int(nperseg), signal_length))
        hop_size_ratio = float(np.clip(hop_size_ratio, 0.05, 0.95))
        noverlap = int(effective_nperseg * (1.0 - hop_size_ratio))
        noverlap = max(0, min(noverlap, effective_nperseg - 1))

        f, _, Zxx = sig.stft(
            self.audio_data,
            fs=self.sample_rate,
            window=window_type,
            nperseg=effective_nperseg,
            noverlap=noverlap,
        )

        magnitude = np.mean(np.abs(Zxx), axis=1)
        magnitude_db = 20 * np.log10(np.maximum(magnitude, 1e-10))

        noise_floor_db = float(np.percentile(magnitude_db, 15))
        adaptive_threshold = max(noise_floor_db + dynamic_threshold_db, -120.0)

        peaks_indices, _ = sig.find_peaks(magnitude_db, prominence=prominence_threshold)
        peaks_indices = [idx for idx in peaks_indices if magnitude_db[idx] >= adaptive_threshold]

        detected_peaks = []
        for idx in peaks_indices:
            q_value = self._estimate_quality_factor(magnitude_db, f, idx)
            detected_peaks.append({
                "frequency": float(f[idx]),
                "magnitude": float(magnitude_db[idx]),
                "quality_factor": float(q_value),
                "dynamic_threshold_db": float(adaptive_threshold),
            })

        self.last_peaks = detected_peaks

        return {
            "frequencies": f.tolist(),
            "magnitudes": magnitude_db.tolist(),
            "peaks": detected_peaks,
            "threshold_db": float(adaptive_threshold),
        }