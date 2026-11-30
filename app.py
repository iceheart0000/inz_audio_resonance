import os
import csv
import numpy as np
import webview
from flask import Flask, render_template, jsonify, request, send_file
from dsp.analyzer import AudioAnalyzer
from dsp.filter import ResonanceFilter
import soundfile as sf

app = Flask(__name__)
analyzer = AudioAnalyzer()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')

def status():
    return jsonify({"status": "Silnik DSP jest gotowy. Wczytaj plik WAV"})

@app.route('/api/load_audio')
def load_audio():
    window = webview.windows[0]
    file_types = ('WAV Files (*.wav)',)
    result = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
    
    if result and len(result) > 0:
        filepath = result[0]
        try:
            metadata = analyzer.load_file(filepath)
            return jsonify({"status": "success", "metadata": metadata})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)})
    
    return jsonify({"status": "cancelled"})

@app.route('/api/load_sample')
def load_sample():
    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'SAMPLE', 'test_guitar.wav')
    if not os.path.exists(sample_path):
        return jsonify({"status": "error", "message": "Brak przykładowego pliku testowego."})

    try:
        metadata = analyzer.load_file(sample_path)
        return jsonify({"status": "success", "metadata": metadata})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/spectrum')
def spectrum():
    try:
        prominence = float(request.args.get('prominence', 10))
        nperseg = int(request.args.get('nperseg', 4096))
        window_type = request.args.get('window', 'hann')
        hop_size = float(request.args.get('hop_size', 0.5))
        q_factor = float(request.args.get('q', 30.0))
        attenuation_db = float(request.args.get('attenuation_db', 12.0))
        dynamic_threshold_db = float(request.args.get('dynamic_threshold_db', 6.0))

        data = analyzer.get_spectrum(
            prominence,
            nperseg,
            window_type,
            hop_size,
            dynamic_threshold_db=dynamic_threshold_db,
        )

        if data.get('peaks'):
            res_filter = ResonanceFilter(analyzer.sample_rate)
            data['filter_curve'] = res_filter.get_filter_response(
                data['frequencies'],
                data['peaks'],
                q_factor=q_factor,
                attenuation_db=attenuation_db,
            )
        else:
            data['filter_curve'] = []

        return jsonify({"status": "success", "data": data})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/filter_and_save')
def filter_and_save():
    if analyzer.audio_data is None:
        return jsonify({"status": "error", "message": "Brak pliku audio."})

    try:
        prominence = float(request.args.get('prominence', 10))
        q_factor = float(request.args.get('q', 30.0))
        attenuation_db = float(request.args.get('attenuation_db', 12.0))
        dynamic_threshold_db = float(request.args.get('dynamic_threshold_db', 6.0))
        nperseg = int(request.args.get('nperseg', 4096))
        window_type = request.args.get('window', 'hann')
        hop_size = float(request.args.get('hop_size', 0.5))

        spectrum_data = analyzer.get_spectrum(
            prominence,
            nperseg=nperseg,
            window_type=window_type,
            hop_size_ratio=hop_size,
            dynamic_threshold_db=dynamic_threshold_db,
        )
        peaks = spectrum_data['peaks']

        if not peaks:
            return jsonify({"status": "error", "message": "Brak rezonansów do usunięcia."})

        res_filter = ResonanceFilter(analyzer.sample_rate)
        filtered_data = res_filter.apply_notch_filters(
            analyzer.audio_data,
            peaks,
            q_factor=q_factor,
            attenuation_db=attenuation_db,
        )

        original_rms = float(np.sqrt(np.mean(analyzer.audio_data ** 2)))
        filtered_rms = float(np.sqrt(np.mean(filtered_data ** 2)))
        reduction_percent = 0.0
        if original_rms > 0:
            reduction_percent = max(0.0, 100.0 * (1.0 - (filtered_rms / original_rms)))
        attenuation_db_value = 0.0
        if filtered_rms > 0:
            attenuation_db_value = max(0.0, 20.0 * np.log10(original_rms / filtered_rms)) if original_rms > 0 else 0.0

        window = webview.windows[0]
        save_result = window.create_file_dialog(
            webview.SAVE_DIALOG,
            save_filename='filtered_output.wav'
        )

        if save_result and len(save_result) > 0:
            save_path = save_result[0]
            sf.write(save_path, filtered_data, analyzer.sample_rate)
            return jsonify({
                "status": "success",
                "message": f"Zapisano: {save_path.split('/')[-1]}",
                "metrics": {
                    "original_rms": round(original_rms, 6),
                    "filtered_rms": round(filtered_rms, 6),
                    "reduction_percent": round(reduction_percent, 2),
                    "attenuation_db": round(float(attenuation_db_value), 2),
                },
            })
        else:
            return jsonify({"status": "cancelled", "message": "Anulowano zapis."})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/compare_windows')
def compare_windows():
    if analyzer.audio_data is None:
        return jsonify({"status": "error", "message": "Brak pliku audio."})

    try:
        prominence = float(request.args.get('prominence', 10))
        nperseg = int(request.args.get('nperseg', 4096))
        hop_size = float(request.args.get('hop_size', 0.5))
        dynamic_threshold_db = float(request.args.get('dynamic_threshold_db', 6.0))
        candidate_windows = ['hann', 'hamming', 'blackman', 'boxcar']

        results = []
        for name in candidate_windows:
            data = analyzer.get_spectrum(
                prominence,
                nperseg,
                name,
                hop_size,
                dynamic_threshold_db=dynamic_threshold_db,
            )
            peaks = data.get('peaks', [])
            dominant = max(peaks, key=lambda p: p.get('magnitude', -1e9), default={'frequency': 0, 'magnitude': 0})
            results.append({
                'window': name,
                'peak_count': len(peaks),
                'dominant_frequency_hz': round(float(dominant.get('frequency', 0)), 2),
                'max_magnitude_db': round(float(dominant.get('magnitude', 0)), 2),
            })

        return jsonify({"status": "success", "data": results})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/export_csv')
def export_csv():
    if not hasattr(analyzer, 'last_peaks') or not analyzer.last_peaks:
        return jsonify({"status": "error", "message": "Brak danych do eksportu. Wykonaj analizę."})
    
    window = webview.windows[0]
    save_result = window.create_file_dialog(
        webview.SAVE_DIALOG, 
        save_filename='rezonanse_raport.csv'
    )
    
    if save_result and len(save_result) > 0:
        save_path = save_result[0]
        try:
            with open(save_path, mode='w', newline='') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerow(["Czestotliwosc_Hz", "Amplituda_dB", "Q_factor", "Prog_dynamiczny_dB"])
                for peak in analyzer.last_peaks:
                    writer.writerow([
                        round(peak.get("frequency", 0), 2),
                        round(peak.get("magnitude", 0), 2),
                        round(peak.get("quality_factor", 0), 2),
                        round(peak.get("dynamic_threshold_db", 0), 2),
                    ])
            return jsonify({"status": "success", "message": f"Zapisano raport CSV: {save_path.split('/')[-1]}"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)})
    else:
        return jsonify({"status": "cancelled", "message": "Anulowano zapis CSV."})

@app.route('/api/play_audio')
def play_audio():
    if hasattr(analyzer, 'filepath') and analyzer.filepath:
        return send_file(analyzer.filepath, mimetype="audio/wav")
    return jsonify({"error": "Brak pliku"}), 404

if __name__ == '__main__':
    window = webview.create_window(
        title='', 
        url=app,
        width=1024, 
        height=768,
        min_size=(800, 600)
    )
    webview.start(debug=False)