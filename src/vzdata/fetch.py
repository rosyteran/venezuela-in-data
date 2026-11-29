"""Download the raw data files, unchanged, into data/raw/."""

from __future__ import annotations

import io
import json
import time
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import requests

TIMEOUT = 60


@dataclass(frozen=True)
class Source:
    key: str
    filename: str
    url: str
    publisher: str
    description: str


WORLD_BANK = "https://api.worldbank.org/v2/country/VEN/indicator/{}?format=json&per_page=200"

SOURCES: tuple[Source, ...] = (
    Source(
        "ovf_inflation",
        "ovf_inflation.csv",
        "https://www.observatoriodefinanzas.org/datos/inflacion-venezuela.csv",
        "Observatorio Venezolano de Finanzas (OVF)",
        "Monthly inflation: the central bank (BCV) series and the independent OVF series.",
    ),
    Source(
        "fred_exchange_rate",
        "fred_DEXVZUS.csv",
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXVZUS",
        "Federal Reserve Bank of St. Louis (FRED)",
        "Daily official bolivares per US dollar (series DEXVZUS).",
    ),
    Source(
        "imf_inflation",
        "imf_PCPIPCH_VEN.json",
        "https://www.imf.org/external/datamapper/api/v1/PCPIPCH/VEN",
        "International Monetary Fund, World Economic Outlook (DataMapper)",
        "Annual average consumer price inflation, % (PCPIPCH), with IMF projections.",
    ),
    Source(
        "wb_gdp_per_capita",
        "wb_NY.GDP.PCAP.KD.json",
        WORLD_BANK.format("NY.GDP.PCAP.KD"),
        "World Bank, World Development Indicators",
        "GDP per person, constant 2015 US dollars.",
    ),
    Source(
        "wb_homicides",
        "wb_VC.IHR.PSRC.P5.json",
        WORLD_BANK.format("VC.IHR.PSRC.P5"),
        "World Bank, World Development Indicators (from UNODC)",
        "Intentional homicides per 100,000 people.",
    ),
    Source(
        "wb_remittances",
        "wb_BX.TRF.PWKR.CD.DT.json",
        WORLD_BANK.format("BX.TRF.PWKR.CD.DT"),
        "World Bank, World Development Indicators",
        "Personal remittances received, current US dollars.",
    ),
    Source(
        "unhcr_displacement",
        "unhcr_population_VEN.json",
        "https://api.unhcr.org/population/v1/population/?coo=VEN&yearFrom=2000&yearTo=2030&limit=100",
        "UNHCR Refugee Data Finder",
        "Venezuelans displaced abroad by year: refugees, asylum seekers, "
        "and other people in need of international protection.",
    ),
)


# EIA publishes its international data as one bulk file (about 25 MB zipped, one
# JSON series per line). Only Venezuela's crude oil series is kept, unchanged.
EIA_BULK_URL = "https://api.eia.gov/bulk/INTL.zip"
EIA_OIL_SERIES = "INTL.57-1-VEN-TBPD.A"  # crude oil incl. lease condensate, thousand barrels/day
EIA_OIL_FILENAME = f"eia_{EIA_OIL_SERIES}.json"


def _get(url: str, attempts: int = 3) -> requests.Response:
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT)  # FRED rejects custom user agents
            response.raise_for_status()
            return response
        except (requests.ConnectionError, requests.Timeout):
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def download(source: Source, raw_dir: Path) -> Path:
    response = _get(source.url)
    path = raw_dir / source.filename
    if source.filename.endswith(".json"):
        json.loads(response.text)  # fail loudly on an HTML error page
    path.write_bytes(response.content)
    return path


def extract_eia_series(bulk_zip: bytes, series_id: str) -> str:
    """Return the one line of the EIA bulk file that holds `series_id`, unchanged."""
    marker = f'"series_id":"{series_id}"'
    with zipfile.ZipFile(io.BytesIO(bulk_zip)) as archive:
        for name in archive.namelist():
            with archive.open(name) as handle:
                for raw_line in handle:
                    line = raw_line.decode("utf-8")
                    if marker in line:
                        json.loads(line)  # fail loudly if the line is not a complete series
                        return line.strip() + "\n"
    raise ValueError(f"{series_id} not found in the EIA bulk file")


def download_eia_oil(raw_dir: Path) -> Path:
    path = raw_dir / EIA_OIL_FILENAME
    path.write_text(extract_eia_series(_get(EIA_BULK_URL).content, EIA_OIL_SERIES))
    return path


def fetch_all(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        path = download(source, raw_dir)
        print(f"  {source.key:<20} -> {path} ({path.stat().st_size:,} bytes)")
    path = download_eia_oil(raw_dir)
    print(f"  {'eia_oil_production':<20} -> {path} ({path.stat().st_size:,} bytes)")
    (raw_dir / "RETRIEVED.txt").write_text(f"{date.today().isoformat()}\n")
