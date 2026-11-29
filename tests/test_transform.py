from pathlib import Path

import pandas as pd
import pytest

from vzdata.transform import bolivar_per_dollar, detect_redenominations, inflation_monthly


def test_detects_only_redenominations_not_devaluations():
    rates = pd.Series(
        [10.0, 3_000.0, 248_209.92, 2.4821, 60.0, 4_171_327.0, 4.171327],
        index=pd.to_datetime(
            ["2018-01-01", "2018-02-05", "2018-08-17", "2018-08-20", "2018-08-21", "2021-09-30", "2021-10-04"]
        ),
    )
    assert detect_redenominations(rates) == [
        (pd.Timestamp("2018-08-20"), 5),
        (pd.Timestamp("2021-10-04"), 6),
    ]


def test_rate_is_continuous_in_old_bolivares(tmp_path: Path):
    raw = tmp_path / "fred.csv"
    raw.write_text(
        "observation_date,DEXVZUS\n"
        "2000-01-03,0.6498\n"
        "2018-08-17,248209.92\n"
        "2018-08-20,2.4820992\n"
        "2021-09-30,4171327.0\n"
        "2021-10-04,4.171327\n"
        "2021-10-05,.\n"
    )
    df = bolivar_per_dollar(raw)
    assert df["rate_old_bolivares"].iloc[0] == pytest.approx(649.8)
    # Same day-to-day value on both sides of each redenomination.
    assert df["rate_old_bolivares"].iloc[2] == pytest.approx(df["rate_old_bolivares"].iloc[1])
    assert df["rate_old_bolivares"].iloc[4] == pytest.approx(df["rate_old_bolivares"].iloc[3])
    assert len(df) == 5  # the "." row (no data) is dropped


def test_gap_is_independent_minus_official(tmp_path: Path):
    raw = tmp_path / "ovf.csv"
    raw.write_text(
        "serie,periodo,variacion_mensual_pct,acumulada_anio_pct,interanual_pct,marca_bcv,fuente,url_fuente\n"
        "BCV,2024-01,1.0,,,,BCV,x\n"
        "BCV,2024-02,2.0,,,(*),BCV,x\n"
        "OVF,2024-01,4.5,,,,OVF,x\n"
    )
    df = inflation_monthly(raw)
    assert df.loc[0, "gap_pts"] == pytest.approx(3.5)
    assert pd.isna(df.loc[1, "gap_pts"])  # no OVF figure that month
    assert df.loc[1, "bcv_flag"] == "(*)"


def test_extracts_one_eia_series_unchanged():
    import io
    import zipfile

    from vzdata.fetch import extract_eia_series

    wanted = '{"series_id":"INTL.57-1-VEN-TBPD.A","data":[["2025",972.6]]}'
    other = '{"series_id":"INTL.57-1-COL-TBPD.A","data":[["2025",745.0]]}'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("INTL.txt", f"{other}\n{wanted}\n")
    assert extract_eia_series(buffer.getvalue(), "INTL.57-1-VEN-TBPD.A") == wanted + "\n"
    with pytest.raises(ValueError):
        extract_eia_series(buffer.getvalue(), "INTL.57-1-XXX-TBPD.A")


def test_oil_production_skips_missing_years(tmp_path: Path):
    from vzdata.transform import eia_oil_production

    raw = tmp_path / "eia.json"
    raw.write_text('{"series_id":"x","data":[["2025",972.6],["1973",3366.0],["1980","NA"]]}')
    df = eia_oil_production(raw)
    assert df["year"].tolist() == [1973, 2025]
    assert df["crude_oil_kbd"].tolist() == pytest.approx([3366.0, 972.6])
