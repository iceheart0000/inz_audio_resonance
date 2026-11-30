# Intelligenty Korektor Rezonansów Audio

Aplikacja desktopowa do analizy i usuwania wąskopasmowych rezonansów z plików WAV.

## Funkcje

- wczytywanie pliku WAV,
- analiza widma w dziedzinie częstotliwości,
- wykrywanie pików rezonansowych z progowaniem dynamicznym,
- porównanie różnych okien FFT,
- filtracja notch IIR z kontrolą Q i tłumienia,
- zapis wyniku do pliku WAV,
- eksport wyników do CSV,
- raport skuteczności filtrowania (RMS, redukcja procentowa).

## Wymagania

- Python 3.10+
- pip

## Instalacja

```bash
cd /Users/jakub/Desktop/INZ
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Jeśli `requirements.txt` nie istnieje, zainstaluj ręcznie:

```bash
pip install flask numpy scipy soundfile pywebview pytest
```

## Uruchomienie

```bash
cd /Users/jakub/Desktop/INZ
source .venv/bin/activate
python3 app.py
```

Po uruchomieniu otworzy się okno aplikacji desktopowej z interfejsem webowym.

## Testy

```bash
cd /Users/jakub/Desktop/INZ
pytest -q
```

## Struktura projektu

- `app.py` — główny punkt wejścia aplikacji,
- `dsp/analyzer.py` — analiza widma i wykrywanie pików,
- `dsp/filter.py` — filtr notch IIR,
- `static/` — zasoby frontendowe,
- `templates/` — szablon interfejsu,
- `tests/` — testy jednostkowe,
- `thesis/` — praca dyplomowa w LaTeX.

## Uwagi

Aplikacja jest zaprojektowana do pracy z sygnałami audio w formacie WAV i wspiera detekcję niepożądanych składowych częstotliwościowych z możliwością ręcznej korekty parametrów filtracji.
