# wood-boiler-heat-analysis: kotłownia na drewno w liczbach

Repozytorium opisuje kotłownię domu: kocioł zgazowujący drewno o mocy 20 kW i zasobnik ciepłej wody użytkowej (CWU) 295 l. Repozytorium zawiera odczyty przyrządów ze zdjęć z telefonu, model zużycia drewna na dobę i na sezon oraz 8 wykresów (NumPy, pandas, Matplotlib, seaborn).

English version: [README.en.md](README.en.md).

![Doba palenia](charts/01-firing-day.png)

## Kotłownia

| Element | Dane |
|---|---|
| Kocioł | ATMOS DC18S, zgazowanie drewna, 20 kW, komora 66 dm³, długość polana co najwyżej 330 mm |
| Sterownik pomp | KG Elektronik CS-08; pokazuje temperaturę kotła i temperaturę CWU |
| Pompa obiegowa | IBO Beta 25-40/180, 13 W w trybie Auto |
| Zawór termostatyczny | ESBE, 60 °C |
| Zawór mieszający | skala 0–10, nastawa ok. 4,5 |
| Zasobnik CWU | Schüco 300-2 L2, 295 l; woda użytkowa: co najwyżej 95 °C i co najwyżej 6 bar |
| Termomanometr zasobnika | Afriso, skala od 0 do 4 bar włącznie |
| Układ | otwarty, bez bufora |

Schemat z odczytami: [docs/boiler-room.html](docs/boiler-room.html) (1 plik, działa offline). Linia ciągła oznacza połączenie widoczne na zdjęciu. Linia przerywana oznacza połączenie do potwierdzenia.

![Schemat kotłowni](docs/boiler-room.png)

## Wyniki

Źródło: wynik komendy `python analysis/charts.py` z 2026-12-09 na danych z katalogu `data/`. Skrót mp oznacza metr przestrzenny drewna.

| Pytanie | Odpowiedź |
|---|---|
| Drewno na dobę przy 0 °C na zewnątrz | 31 kg (pasmo współczynnika strat domu: od 17 do 50 kg włącznie) |
| Drewno na dobę przy −10 °C | 49 kg |
| Drewno od grudnia do lutego | 2 767 kg, 6,9 mp, 31 kg na dobę |
| Drewno na sezon od października 2026 do kwietnia 2027 | 5 140 kg, 12,8 mp (pasmo 2 634–9 948 kg) |
| Średnia moc kotła w 1 popołudniu palenia | 11,8 kW (13,5 kg drewna w 3,9 h) |
| Ciepło przyjęte przez zasobnik CWU, 34 → 57 °C | 7,8 kWh; potem 370 l wody 40 °C |
| Termometr kotła a czujnik sterownika | termometr pokazuje o 5 K mniej |
| Rozszerzalność wody w zasobniku przy 57 °C | +4,5 l |
| Cena drewna, przy której prąd w taryfie nocnej kosztuje tyle samo | 883 zł za mp (728–1 059) |
| Prąd pompy, wentylatora i sterownika | 1,61 kWh na dobę palenia |

| | |
|---|---|
| ![Drewno na dobę](charts/06-wood-per-day.png) | ![Drewno na miesiąc](charts/05-wood-per-month.png) |
| ![Ładowanie zasobnika](charts/02-tank-charging.png) | ![Stopniodni](charts/04-degree-days.png) |
| ![Przyrządy](charts/03-instruments.png) | ![Rozszerzalność wody](charts/07-water-expansion.png) |
| ![Koszt ciepła](charts/08-heat-cost.png) | |

## Szybki start

```sh
git clone https://github.com/maciejszulia/wood-boiler-heat-analysis.git
cd wood-boiler-heat-analysis
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python analysis/charts.py --test      # asercje na każdy wzór
.venv/bin/python analysis/charts.py             # zapisuje charts/*.png i wypisuje liczby
.venv/bin/python analysis/charts.py --lang en   # wykresy po angielsku w charts/en/
```

## Sposób działania

1. Zdjęcie każdego przyrządu daje 1 wiersz pliku `data/readings.csv`: godzina zdjęcia, czujnik, wartość, jednostka. Kolumna `certain` ma wartość 1 dla wyświetlacza cyfrowego i wartość 0 dla tarczy odczytanej okiem.
2. Każdy wsad drewna daje 1 wiersz pliku `data/loads.csv`. Masa wsadu to szacunek ze zdjęcia komory.
3. Plik `data/daily_temps.csv` zawiera średnie dobowe temperatury zewnętrzne z 5 lat (archiwum Open-Meteo). Plik `data/params.json` zawiera każdy parametr modelu z jednostką.
4. Skrypt `analysis/charts.py` liczy model i rysuje wykresy.

Ciepło z drewna o masie $m$, wartości opałowej $W$ i sprawności kotła $\eta$:

$$E = m \, W \, \eta$$

Drewno na dobę o średniej temperaturze zewnętrznej $\bar T$. Symbol $H$ oznacza współczynnik strat domu, $T_b$ temperaturę bazową, $P_{cwu}$ średnią moc CWU:

$$m_d = \frac{24 \, H \, \max(0,\ T_b - \bar T) + 24 \, P_{cwu}}{W \, \eta}$$

Moc CWU to dobowy pobór wody plus strata postojowa zasobnika. Symbole: $V_d$ litry na dobę o temperaturze użycia $T_u$, $T_c$ woda zimna, $T_s$ nastawa zasobnika, $T_k$ temperatura kotłowni, $\tau$ stała stygnięcia:

$$P_{cwu} = \frac{V_d \, \rho \, c_p \, (T_u - T_c)}{3600 \cdot 24} + \frac{C \, (T_s - T_k)}{\tau}, \qquad C = \frac{V \rho c_p}{3600}$$

Suma miesiąca zawiera stopniodni każdej doby miesiąca. Doba zmierzona wchodzi do sumy 1 raz. Każda inna doba bierze tę samą datę z każdego z 5 poprzednich lat, co daje 5 sum. Wynik środkowy to średnia z 5 sum razem z $H$. Dolna granica pasma to najmniejsza suma z dolną granicą $H$. Górna granica pasma to największa suma z górną granicą $H$.

Woda o temperaturze użycia w zasobniku o temperaturze $T$, z poprawką $f$ na mieszanie warstw:

$$V_{u} = f \, V \, \frac{T - T_c}{T_u - T_c}$$

Koszt ciepła z drewna o cenie $c$ za mp i masie $k$ kg na mp:

$$c_{ciepło} = \frac{c}{k \, W \, \eta}$$

Kolory serii mają stałą kolejność 4 barw, sprawdzoną pod kątem odróżniania barw przy daltonizmie. Każda seria ma też własny znacznik i podpis przy linii.

## Granice

- Współczynnik strat domu $H = 0{,}26$ kW/K (pasmo 0,14–0,44) to założenie z powierzchni domu i z typowego rocznego zapotrzebowania. To założenie wyznacza szerokość każdego pasma drewna. Tydzień ważonych wsadów zastąpi założenie wartością zmierzoną.
- Masy wsadów to szacunki ze zdjęć, a nie wyniki ważenia.
- Dokładność odczytu tarczy wynosi ok. ±2 K.
- Dane obejmują 1 popołudnie i 1 noc palenia. Liczby sezonu pochodzą z modelu i z archiwum temperatur, a nie z dziennika całego sezonu.
- Doba bez pomiaru bierze temperatury z 5 poprzednich lat, a nie prognozę pogody.

## Licencja i autor

Licencja MIT. Autor: Maciej Szulia.
