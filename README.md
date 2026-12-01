# Aplikacja do automatycznej detekcji i tłumienia rezonansów w plikach WAV

Aplikacja desktopowa do analizy i usuwania wąskopasmowych rezonansów z plików WAV.

## Funkcje

- wczytywanie pliku WAV,
- analiza widma w dziedzinie częstotliwości,
- wykrywanie pików rezonansowych z progiem dynamicznym,
- porównanie trybów okienkowania STFT,
- filtracja notch IIR z kontrolą Q i tłumienia,
- zapis wyniku do pliku WAV,
- eksport wyników do CSV,
- raport skuteczności filtrowania.

## Instalacja

```bash
cd <lokalizacja_katalogu_projektu>
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

```bash
cd <lokalizacja_katalogu_projektu>
source .venv/bin/activate
python3 app.py
```

## Testy

```bash
cd <NAZWA_KATALOGU_PROJEKTU>
pytest -q
```

## Struktura projektu

- `app.py` — punkt wejścia aplikacji,
- `dsp/analyzer.py` — analiza widma i wykrywanie pików,
- `dsp/filter.py` — filtr notch IIR,
- `static/` — zasoby frontendowe,
- `templates/` — szablon interfejsu,
- `tests/` — testy jednostkowe,
- `index.html` - szablon widoku użytkownika.


Aplikacja jest zaprojektowana do pracy z plikami audio w formacie WAV i wspiera detekcję niepożądanych składowych częstotliwościowych z możliwością ręcznej korekty parametrów filtracji.
