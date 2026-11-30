# Venezuela in data

Venezuela's economy in nine charts, told in order. They cover oil production, the fall in income, hyperinflation, the bolívar, whose inflation numbers to trust, the people who left, the money they send home, and violent crime. All the data is public and downloaded by one command. All the charts are rebuilt from that data.

The [Venezuela data stories](https://github.com/rosyteran/venezuela-data-stories) use these tables and charts. Read them at [rosyteran.github.io/venezuela-data-stories](https://rosyteran.github.io/venezuela-data-stories/).

What it shows: a tested Python pipeline (pandas, matplotlib) that pulls from six public sources, finds the currency redenominations in the exchange-rate data instead of hard-coding them, and never fills in missing values.

**Status:** active. Data last downloaded 2026-11-28. More chapters are planned (see [Next](#next)).

Needs Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/rosyteran/venezuela-in-data && cd venezuela-in-data
uv run vzdata all     # download the data, build the tables, draw the charts
uv run vzdata fetch   # download the data only
uv run vzdata build   # rebuild tables and charts from data/raw/ only
uv run pytest         # run the tests
```

Each chart is drawn from a table in [`data/processed/`](data/processed/); charts 5 and 6 share one. The raw downloads are in [`data/raw/`](data/raw/), and `RETRIEVED.txt` holds the download date. They are unchanged, except the EIA file: the EIA publishes its international data as one large bulk file, so only Venezuela's crude oil series is kept from it, as it appears in the bulk file (retrieved 2026-11-28).

---

## 1. Oil: from 3 million barrels a day to half a million

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01-oil-production-dark.png">
  <img alt="Area chart of Venezuela's crude oil production, 1973 to 2025, falling from 3.2 million barrels a day in 1997 to 0.53 million in 2020, then rising to 0.97 million in 2025." src="charts/01-oil-production-light.png">
</picture>

Oil is where the story starts. Venezuela pumped 3.2 million barrels a day in 1997. By 2020 it pumped 0.53 million, 83% less. Production recovered to 0.97 million barrels a day in 2025, under a third of the 1997 level.

## 2. Income per person

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02-gdp-per-capita-dark.png">
  <img alt="Line chart of Venezuela's GDP per person in constant 2015 US dollars, 1960 to 2025, falling 73% from 2008 to 2020." src="charts/02-gdp-per-capita-light.png">
</picture>

GDP per person fell 73%, from $4,656 in 2008 to $1,256 in 2020 (in constant 2015 dollars). By 2025 it had recovered only to $1,519.

## 3. From ordinary inflation to hyperinflation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03-inflation-long-run-dark.png">
  <img alt="Log-scale line chart of Venezuela's annual inflation, 1980 to 2027, peaking at 65,374% in 2018 by the IMF's figures." src="charts/03-inflation-long-run-light.png">
</picture>

By the IMF's figures, inflation peaked at 65,374% in 2018. Years from the download year onward are IMF projections and are drawn dashed. The IMF has revised its estimates for these years, and other sources give different peaks.

## 4. Fourteen zeros

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/04-bolivar-per-dollar-dark.png">
  <img alt="Log-scale line chart of the official bolívar-per-dollar rate, 2000 to 2026, restated in pre-2008 bolívares, with the 2008, 2018 and 2021 redenominations and the February 2018 switch to an auction rate marked." src="charts/04-bolivar-per-dollar-light.png">
</picture>

Venezuela removed zeros from its currency three times: 3 in 2008, 5 in 2018 and 6 in 2021. Put the whole history back into pre-2008 bolívares, and one US dollar went from 650 bolívares in January 2000 to about 92 quadrillion (9.2 × 10¹⁶) in November 2026.

*Method:* FRED's series DEXVZUS already restates the years before 2008 in the 2008 currency. The code multiplies by 1,000 to undo that. It finds the 2018 and 2021 redenominations in the data itself: a one-day drop to 1/100,000 or 1/1,000,000 of the day before is the only kind of jump that counts. Devaluations push the rate up, so they are never mistaken for redenominations. Tests cover this logic. This is the official rate; the street rate was often much higher. The largest one-day rise came in February 2018: from 9.98 to 24,938 bolívares fuertes (the name of the bolívar from 2008 to 2018) per dollar over three trading days. It is the series switching from the fixed DIPRO rate to the DICOM auction rate, not a single day of trading, and the chart labels it.

## 5. Monthly inflation: central bank against independent estimate

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/05-inflation-bcv-vs-ovf-dark.png">
  <img alt="Line chart of monthly inflation in Venezuela, January 2023 to October 2026, from the central bank (BCV) and the independent Observatorio Venezolano de Finanzas (OVF), with the 17 months that have both estimates shaded." src="charts/05-inflation-bcv-vs-ovf-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/06-inflation-gap-dark.png">
  <img alt="Column chart of the monthly gap between the OVF and BCV inflation estimates, January 2024 to May 2025." src="charts/06-inflation-gap-light.png">
</picture>

Both series cover the same 17 months, January 2024 to May 2025 (shaded). In 14 of those months, the independent estimate was higher than the central bank's. The average gap was 2.0 percentage points a month. Compounded over the 17 months, that adds up to 279% inflation by the OVF's count and 175% by the BCV's.

*Notes:* the OVF series in this file ends in May 2025. In February 2024 the OVF measured prices falling 0.5%, so the chart's axis goes below zero. The source file marks BCV values from January 2025 onward with `(*)`, and it doesn't explain what the mark means, so the flag is kept in the table (`bcv_flag`) but not interpreted. The two organizations measure prices in different ways.

## 6. People who left

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/07-displaced-abroad-dark.png">
  <img alt="Stacked column chart of Venezuelans abroad counted by UNHCR, 2014 to 2026: refugees, asylum seekers, and other people in need of international protection, reaching 7.7 million." src="charts/07-displaced-abroad-light.png">
</picture>

UNHCR now counts 7.7 million Venezuelans abroad as refugees, asylum seekers, or "other people in need of international protection." UNHCR began reporting the last category in 2018, which explains the jump that year. The chart counts only people in UNHCR's protection categories, not everyone who has emigrated.

## 7. Money sent home

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/08-remittances-dark.png">
  <img alt="Line chart of personal remittances received by Venezuela, 2000 to 2025, rising from near zero before 2015 to $4.3 billion in 2025." src="charts/08-remittances-light.png">
</picture>

Remittances stayed under $0.25 billion a year before 2015, then reached $4.3 billion in 2025, rising over the same years as emigration.

## 8. Homicides

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/09-homicides-dark.png">
  <img alt="Line chart of intentional homicides per 100,000 people in Venezuela, 1990 to 2022, peaking at 63 in 2014." src="charts/09-homicides-light.png">
</picture>

The official homicide rate peaked at 63 per 100,000 people in 2014. Gaps in the line are years with no figure, and the code never fills them in. Independent counts, such as the [Observatorio Venezolano de Violencia](https://observatoriodeviolencia.org.ve/), are often higher. Part of the later fall coincides with millions of people leaving the country.

---

## Sources

| Data | Publisher | Link |
|---|---|---|
| Monthly inflation, BCV and OVF | Observatorio Venezolano de Finanzas | [CSV](https://www.observatoriodefinanzas.org/datos/inflacion-venezuela.csv) |
| Official exchange rate (DEXVZUS) | Federal Reserve Bank of St. Louis, FRED | [series](https://fred.stlouisfed.org/series/DEXVZUS) |
| Annual inflation (PCPIPCH) | IMF World Economic Outlook | [DataMapper](https://www.imf.org/external/datamapper/PCPIPCH@WEO/VEN) |
| GDP per person, remittances, homicides | World Bank, World Development Indicators | [Venezuela](https://data.worldbank.org/country/venezuela-rb) |
| Crude oil production (INTL.57-1-VEN-TBPD.A) | U.S. Energy Information Administration, International Energy Statistics | [bulk file](https://www.eia.gov/opendata/bulk/INTL.zip) |
| Venezuelans displaced abroad | UNHCR Refugee Data Finder | [API](https://api.unhcr.org/docs/refugee-statistics.html) |

## Next

- **Poverty:** the [ENCOVI](https://www.proyectoencovi.com/) living-conditions survey from Universidad Católica Andrés Bello (UCAB).
- **The street exchange rate:** find a reliable historical source and measure its gap with the official rate.
- **Inflation and emigration together:** test whether high-inflation years come before rises in emigration.

## How this was built

This project was built with help from Claude Code, an AI coding assistant. The charts follow a fixed color system. The palette was checked for color-blind readers: its three series colors pass colorblind-separation checks in light and dark mode (see `src/vzdata/style.py`), every chart is drawn for both light and dark mode, and every chart is drawn from a data table.

License: [MIT](LICENSE) (the code). The data belongs to its publishers, under their own terms.
