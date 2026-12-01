# Aplikacja do automatycznej detekcji i tłumienia rezonansów w plikach WAV

## Funkcje

- wczytywanie pliku WAV,
- analiza widma w dziedzinie częstotliwości,
- wykrywanie pików rezonansowych z progiem dynamicznym,
- porównanie trybów okienkowania STFT,
- filtracja notch IIR z kontrolą tłumienia i Q,
- zapis przefiltrowanego sygnału do pliku WAV,
- zapis danych do pliku CSV,
- raport filtrowania.

## Instalacja

```bash
cd <lokalizacja__projektu>
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

```bash
cd <lokalizacja_projektu>
source .venv/bin/activate
python3 app.py
```

## Testy

```bash
cd <lokalizacja_projektu>
pytest -q
```

## Struktura projektu

- `app.py` — główny plik,
- `dsp/analyzer.py` — analiza widmowa i wykrywanie pików,
- `dsp/filter.py` — filtracja notch IIR,
- `static/` — frontend,
- `templates/index.html` — szablon widoku użytkownika,
- `tests/` — testy jednostkowe.


Aplikacja jest narzędziem zaprojektowanym do pracy z plikami audio w bezstratnym formacie WAV. Aplikacja umożliwia detekcję niepożądanych składowych częstotliwościowych z możliwością ręcznego strojenia parametrów filtracji.
