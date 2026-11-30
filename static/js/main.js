document.addEventListener("DOMContentLoaded", () => {
    const statusBar = document.getElementById("status-bar");
    const canvas = document.getElementById("spectrumCanvas");
    const ctx = canvas.getContext("2d");
    
    const btnLoadAudio = document.getElementById("btn-load-audio");
    const btnLoadSample = document.getElementById("btn-load-sample");
    const btnProcess = document.getElementById("btn-process");
    const btnSaveAudio = document.getElementById("btn-save-audio");
    const btnExportCsv = document.getElementById("btn-export-csv");
    const peaksTableBody = document.querySelector("#peaks-table tbody");
    const windowComparisonTableBody = document.querySelector("#window-comparison-table tbody");

    const summaryPeaks = document.getElementById("summary-peaks");
    const summaryThreshold = document.getElementById("summary-threshold");
    const summaryDominant = document.getElementById("summary-dominant");
    const summaryWindow = document.getElementById("summary-window");

    const prominenceSlider = document.getElementById("prominence-slider");
    const prominenceVal = document.getElementById("prominence-val");
    const dynamicThresholdSlider = document.getElementById("dynamic-threshold-slider");
    const dynamicThresholdVal = document.getElementById("dynamic-threshold-val");
    const qSlider = document.getElementById("q-slider");
    const qVal = document.getElementById("q-val");
    const attenuationSlider = document.getElementById("attenuation-slider");
    const attenuationVal = document.getElementById("attenuation-val");
    const nfftSelect = document.getElementById("nfft-select");
    const windowSelect = document.getElementById("window-select");
    const hopSelect = document.getElementById("hop-select");

    const triggerAnalysis = () => {
        if (statusBar.innerText.includes("Wczytano") || statusBar.innerText.includes("Wykryto")) {
            btnProcess.click(); 
        }
    };

    prominenceSlider.addEventListener("input", () => prominenceVal.innerText = prominenceSlider.value);
    dynamicThresholdSlider.addEventListener("input", () => dynamicThresholdVal.innerText = dynamicThresholdSlider.value);
    qSlider.addEventListener("input", () => qVal.innerText = qSlider.value);
    attenuationSlider.addEventListener("input", () => attenuationVal.innerText = attenuationSlider.value);

    prominenceSlider.addEventListener("change", triggerAnalysis);
    dynamicThresholdSlider.addEventListener("change", triggerAnalysis);
    qSlider.addEventListener("change", triggerAnalysis);
    attenuationSlider.addEventListener("change", triggerAnalysis);
    nfftSelect.addEventListener("change", triggerAnalysis);
    windowSelect.addEventListener("change", triggerAnalysis);
    hopSelect.addEventListener("change", triggerAnalysis);

    // Czyszczenie tła dopasowane do nowego CSS
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#66fcf1";
    ctx.font = "16px -apple-system, sans-serif";
    //ctx.fillText("Wczytaj plik audio", 20, 30);

    fetch('/api/status')
        .then(response => response.json())
        .then(data => {
            statusBar.innerText = `Status: ${data.status}`;
            statusBar.style.color = "#66fcf1";
        })
        .catch(err => {
            statusBar.innerText = "Błąd połączenia z silnikiem DSP";
            statusBar.style.color = "#ff4c4c";
        });

    function handleAudioLoad(loadUrl, successText) {
        statusBar.innerText = successText;
        statusBar.style.color = "#ffdd57";

        fetch(loadUrl)
            .then(response => response.json())
            .then(data => {
                if (data.status === "success") {
                    const meta = data.metadata;
                    statusBar.innerText = `Wczytano: ${meta.filename} (${meta.duration}s, ${meta.sample_rate} Hz)`;
                    statusBar.style.color = "#28a745";

                    const audioPlayer = document.getElementById("audio-player");
                    audioPlayer.src = `/api/play_audio?t=${new Date().getTime()}`;
                    audioPlayer.style.display = "block";
                } else if (data.status === "cancelled") {
                    statusBar.innerText = "Anulowano wybór pliku.";
                    statusBar.style.color = "#c5c6c7";
                } else {
                    statusBar.innerText = `Błąd: ${data.message}`;
                    statusBar.style.color = "#ff4c4c";
                }
            })
            .catch(err => {
                console.error(err);
                statusBar.innerText = "Błąd komunikacji podczas ładowania pliku.";
                statusBar.style.color = "#ff4c4c";
            });
    }

    btnLoadAudio.addEventListener("click", () => {
        handleAudioLoad('/api/load_audio', 'Otwieranie pliku...');
    });

    if (btnLoadSample) {
        btnLoadSample.addEventListener("click", () => {
            handleAudioLoad('/api/load_sample', 'Wczytywanie przykładowego pliku...');
        });
    }

    btnProcess.addEventListener("click", () => {
        statusBar.innerText = "Trwa analiza widma i ekstrakcja cech...";
        statusBar.style.color = "#ffdd57";

        fetch(`/api/spectrum?prominence=${prominenceSlider.value}&nperseg=${nfftSelect.value}&window=${windowSelect.value}&hop_size=${hopSelect.value}&q=${qSlider.value}&attenuation_db=${attenuationSlider.value}&dynamic_threshold_db=${dynamicThresholdSlider.value}`)
            .then(response => response.json())
            .then(res => {
                if (res.status === "success") {
                    drawSpectrum(res.data.frequencies, res.data.magnitudes, res.data.peaks, res.data.filter_curve);
                    updateAnalysisSummary(res.data.peaks, res.data.threshold_db, windowSelect.value);
                    btnExportCsv.style.display = "inline-block";

                    fetch(`/api/compare_windows?prominence=${prominenceSlider.value}&nperseg=${nfftSelect.value}&window=${windowSelect.value}&hop_size=${hopSelect.value}&dynamic_threshold_db=${dynamicThresholdSlider.value}`)
                        .then(response => response.json())
                        .then(compareRes => {
                            if (compareRes.status === "success") {
                                renderWindowComparison(compareRes.data);
                            }
                        })
                        .catch(() => {
                            renderWindowComparison([]);
                        });

                    statusBar.innerText = `Wykryto ${res.data.peaks.length} rezonansów (próg ${res.data.threshold_db.toFixed(1)} dB)`;
                    statusBar.style.color = "#28a745";
                } else {
                    statusBar.innerText = `Błąd DSP: ${res.message}`;
                    statusBar.style.color = "#ff4c4c";
                }
            })
            .catch(err => {
                console.error(err);
                statusBar.innerText = "Błąd komunikacji z silnikiem DSP.";
                statusBar.style.color = "#ff4c4c";
            });
    });

    if (btnSaveAudio) {
        btnSaveAudio.addEventListener("click", () => {
            statusBar.innerText = "Filtrowanie sygnału kaskadą IIR...";
            statusBar.style.color = "#ffdd57";

            fetch(`/api/filter_and_save?prominence=${prominenceSlider.value}&q=${qSlider.value}&attenuation_db=${attenuationSlider.value}&dynamic_threshold_db=${dynamicThresholdSlider.value}&nperseg=${nfftSelect.value}&window=${windowSelect.value}&hop_size=${hopSelect.value}`)
                .then(response => response.json())
                .then(res => {
                    if (res.status === "success") {
                        const metrics = res.metrics || {};
                        const reduction = metrics.reduction_percent != null ? ` | redukcja ${Number(metrics.reduction_percent).toFixed(2)}%` : "";
                        const attenuation = metrics.attenuation_db != null ? ` | tłumienie ${Number(metrics.attenuation_db).toFixed(2)} dB` : "";
                        statusBar.innerText = `${res.message}${reduction}${attenuation}`;
                        statusBar.style.color = "#28a745";
                    } else if (res.status === "cancelled") {
                        statusBar.innerText = res.message;
                        statusBar.style.color = "#c5c6c7";
                    } else {
                        statusBar.innerText = `Błąd: ${res.message}`;
                        statusBar.style.color = "#ff4c4c";
                    }
                })
                .catch(err => {
                    console.error(err);
                    statusBar.innerText = "Błąd komunikacji podczas filtrowania.";
                    statusBar.style.color = "#ff4c4c";
                });
        });
    }

    if (btnExportCsv) {
        btnExportCsv.addEventListener("click", () => {
            fetch('/api/export_csv')
                .then(response => response.json())
                .then(res => {
                    if (res.status === "success") {
                        statusBar.innerText = res.message;
                        statusBar.style.color = "#28a745";
                    } else if (res.status === "cancelled") {
                        statusBar.innerText = res.message;
                        statusBar.style.color = "#c5c6c7";
                    } else {
                        statusBar.innerText = `Błąd: ${res.message}`;
                        statusBar.style.color = "#ff4c4c";
                    }
                })
                .catch(err => {
                    console.error(err);
                    statusBar.innerText = "Błąd komunikacji przy eksporcie CSV.";
                    statusBar.style.color = "#ff4c4c";
                });
        });
    }

    function renderPeakTable(peaks) {
        if (!peaksTableBody) return;

        if (!peaks || !peaks.length) {
            peaksTableBody.innerHTML = '<tr><td colspan="4">Brak danych. Wykonaj analizę widma.</td></tr>';
            return;
        }

        peaksTableBody.innerHTML = peaks
            .map((peak, index) => {
                const frequency = Number(peak.frequency || 0).toFixed(1);
                const magnitude = Number(peak.magnitude || 0).toFixed(1);
                const q = Number(peak.quality_factor || 0).toFixed(1);
                return `
                    <tr>
                        <td>${index + 1}</td>
                        <td>${frequency} Hz</td>
                        <td>${magnitude} dB</td>
                        <td>${q}</td>
                    </tr>
                `;
            })
            .join('');
    }

    function renderWindowComparison(results) {
        if (!windowComparisonTableBody) return;

        if (!results || !results.length) {
            windowComparisonTableBody.innerHTML = '<tr><td colspan="4">Brak danych. Wykonaj analizę widma.</td></tr>';
            return;
        }

        windowComparisonTableBody.innerHTML = results
            .map(result => `
                <tr>
                    <td>${result.window}</td>
                    <td>${result.peak_count}</td>
                    <td>${Number(result.dominant_frequency_hz || 0).toFixed(1)} Hz</td>
                    <td>${Number(result.max_magnitude_db || 0).toFixed(1)} dB</td>
                </tr>
            `)
            .join('');
    }

    function updateAnalysisSummary(peaks, thresholdDb, windowName) {
        if (!peaks || !peaks.length) {
            summaryPeaks.textContent = "0";
            summaryThreshold.textContent = `${Number(thresholdDb || 0).toFixed(1)} dB`;
            summaryDominant.textContent = "0 Hz";
            summaryWindow.textContent = windowName || "Hann";
            renderPeakTable([]);
            return;
        }

        const dominantPeak = peaks.reduce((max, peak) => peak.magnitude > max.magnitude ? peak : max, peaks[0]);
        summaryPeaks.textContent = String(peaks.length);
        summaryThreshold.textContent = `${Number(thresholdDb || 0).toFixed(1)} dB`;
        summaryDominant.textContent = `${Math.round(dominantPeak.frequency)} Hz`;
        summaryWindow.textContent = windowName || "Hann";
        renderPeakTable(peaks);
    }

    function drawSpectrum(frequencies, magnitudes, peaks, filterCurve) {
        ctx.fillStyle = "#000000";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        const maxDb = Math.max(...magnitudes);
        const minDb = Math.max(-100, Math.min(...magnitudes)); 
        const maxFreq = frequencies[frequencies.length - 1]; 

        
        ctx.beginPath();
        ctx.strokeStyle = "#10b981"; 
        ctx.lineWidth = 1.5;

        for (let i = 0; i < frequencies.length; i++) {
            const x = (frequencies[i] / maxFreq) * canvas.width;
            let yDb = magnitudes[i];
            if (yDb < minDb) yDb = minDb;
            const y = canvas.height - ((yDb - minDb) / (maxDb - minDb)) * canvas.height;

            if (i === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
        }
        ctx.stroke();

        
        if (filterCurve && filterCurve.length > 0) {
            ctx.beginPath();
            ctx.strokeStyle = "rgba(255, 140, 0, 0.85)"; 
            ctx.lineWidth = 2.5;
            
            for (let i = 0; i < frequencies.length; i++) {
                const x = (frequencies[i] / maxFreq) * canvas.width;
                const y = 20 - (filterCurve[i] * 3); 
                
                if (i === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            }
            ctx.stroke();
        }

        
        if (peaks && peaks.length > 0) {
            ctx.fillStyle = "#ff4c4c";
            peaks.forEach(peak => {
                const x = (peak.frequency / maxFreq) * canvas.width;
                let yDb = peak.magnitude;
                if (yDb < minDb) yDb = minDb;
                const y = canvas.height - ((yDb - minDb) / (maxDb - minDb)) * canvas.height;

                ctx.beginPath();
                ctx.arc(x, y, 4.5, 0, 2 * Math.PI);
                ctx.fill();
            });
        }
    }
});