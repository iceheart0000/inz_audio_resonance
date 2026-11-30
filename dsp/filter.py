import numpy as np
import scipy.signal as sig


class ResonanceFilter:
    def __init__(self, sample_rate):
        self.sample_rate = sample_rate

    def _build_notch(self, frequency_hz, q_factor, attenuation_db=0.0):
        if frequency_hz <= 0 or frequency_hz >= self.sample_rate / 2:
            return None

        b, a = sig.iirnotch(w0=frequency_hz, Q=max(q_factor, 0.5), fs=self.sample_rate)
        gain = 10 ** (-abs(float(attenuation_db)) / 20.0)
        return np.asarray(b, dtype=np.float64) * gain, np.asarray(a, dtype=np.float64)

    def apply_notch_filters(self, audio_data, peaks, q_factor=30.0, attenuation_db=12.0):
        filtered_audio = np.copy(np.asarray(audio_data, dtype=np.float64))

        for peak in peaks:
            if not isinstance(peak, dict):
                continue

            freq = peak.get("frequency")
            if freq is None:
                continue

            effective_q = float(peak.get("quality_factor", q_factor))
            effective_q = max(float(q_factor), effective_q if np.isfinite(effective_q) else float(q_factor))
            notch = self._build_notch(float(freq), effective_q, attenuation_db)
            if notch is None:
                continue

            b, a = notch
            filtered_audio = sig.lfilter(b, a, filtered_audio)

        return filtered_audio

    def get_filter_response(self, frequencies, peaks, q_factor=30.0, attenuation_db=12.0):
        freq_array = np.asarray(frequencies, dtype=np.float64)
        combined_response = np.zeros(len(freq_array), dtype=np.float64)

        for peak in peaks:
            if not isinstance(peak, dict):
                continue

            freq = peak.get("frequency")
            if freq is None:
                continue

            effective_q = float(peak.get("quality_factor", q_factor))
            effective_q = max(float(q_factor), effective_q if np.isfinite(effective_q) else float(q_factor))
            notch = self._build_notch(float(freq), effective_q, attenuation_db)
            if notch is None:
                continue

            b, a = notch
            _, h = sig.freqz(b, a, worN=freq_array, fs=self.sample_rate)
            mag_db = 20 * np.log10(np.maximum(np.abs(h), 1e-10))
            combined_response += mag_db

        return combined_response.tolist()