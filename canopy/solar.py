"""Energy yield: pvlib model on NSRDB typical-year weather.

Chain: sun position -> Perez transposition -> incidence-angle loss -> rear-side
irradiance (single elevated row) -> cell temperature -> DC power -> wiring and
system losses -> inverter. Tree-line shading is a far-horizon beam block.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd
import pvlib

from . import geometry
from .params import ROOT, P

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@lru_cache(maxsize=4)
def _read_weather(path: str, utc_offset_h: int) -> pd.DataFrame:
    df = pd.read_csv(path, comment="#")
    start = pd.Timestamp("2021-01-01 00:30", tz=f"Etc/GMT{-utc_offset_h:+d}")
    df.index = pd.date_range(start, periods=len(df), freq="1h")
    return df


def weather(p: P) -> pd.DataFrame:
    return _read_weather(str(ROOT / p.site.weather_file), p.site.utc_offset_h)


def horizon_elevation_deg(sun_az_deg, p: P, array_height_ft: float, setback_ft: float | None = None):
    """Apparent elevation of the tree line seen from the array, by sun azimuth."""
    t = p.site.trees
    setback = t.setback_ft if setback_ft is None else setback_ft
    normal = math.radians(t.line_bearing_deg - 90)  # points from the array to the trees
    comp = np.cos(np.radians(sun_az_deg) - normal)
    dist = np.where(comp > 1e-3, setback / np.maximum(comp, 1e-3), np.inf)
    return np.degrees(np.arctan2(max(t.height_ft - array_height_ft, 0.0), dist))


def simulate(p: P, tilt=None, azimuth=None, shading=True, setback_ft=None, bifacial=True, g: P | None = None) -> P:
    """Hourly simulation of the whole array (all modules). Returns energy in kWh. g: another geometry than the design's (parking study)."""
    tilt = p.layout.tilt_deg if tilt is None else tilt
    azimuth = p.layout.azimuth_deg if azimuth is None else azimuth
    g = geometry.build(p) if g is None else g
    w = weather(p)
    lat, lon = p.site.latitude_deg, p.site.longitude_deg
    sp = pvlib.solarposition.get_solarposition(w.index, lat, lon, altitude=p.site.elevation_ft * 0.3048)
    zen, az = sp["apparent_zenith"], sp["azimuth"]
    cosz = np.cos(np.radians(sp["zenith"])).clip(lower=0)
    dni, dhi = w["dni_w_m2"].copy(), w["dhi_w_m2"]
    ghi = dni * cosz + dhi
    h_ft = g.mean_roof_height / 12
    blocked = pd.Series(False, index=w.index)
    if shading:
        blocked = sp["apparent_elevation"] < horizon_elevation_deg(az.to_numpy(), p, h_ft, setback_ft)
    dni_s = dni.where(~blocked, 0.0)
    ghi_s = dni_s * cosz + dhi
    dni_extra = pvlib.irradiance.get_extra_radiation(w.index)
    am = pvlib.atmosphere.get_relative_airmass(zen)
    albedo = w["albedo"]
    poa = pvlib.irradiance.get_total_irradiance(
        tilt, azimuth, zen, az, dni_s, ghi_s, dhi, dni_extra=dni_extra, airmass=am, albedo=albedo, model="perez"
    ).fillna(0.0)
    aoi = pvlib.irradiance.aoi(tilt, azimuth, zen, az)
    iam_b = pvlib.iam.physical(aoi)
    iam_d = pvlib.iam.marion_diffuse("physical", tilt)
    front = poa["poa_direct"] * iam_b + poa["poa_sky_diffuse"] * iam_d["sky"] + poa["poa_ground_diffuse"] * iam_d["ground"]

    rear = pd.Series(0.0, index=w.index)
    if bifacial:
        width_m = g.slope_len * 0.0254
        pitch_m = 60.0  # one isolated row: neighbours are effectively absent
        rear_poa = pvlib.bifacial.infinite_sheds.get_irradiance_poa(
            180 - tilt, (azimuth + 180) % 360, zen, az, gcr=width_m / pitch_m, height=h_ft * 0.3048,
            pitch=pitch_m, ghi=ghi_s, dhi=dhi, dni=dni_s, albedo=albedo, dni_extra=dni_extra, model="haydavies",
        )["poa_global"].fillna(0.0)
        rear = rear_poa * p.panel.bifaciality * p.solar.rear_shading_factor
    eff = front + rear

    tcell = pvlib.temperature.sapm_cell(poa["poa_global"], w["temp_air_c"], w["wind_speed_m_s"],
                                        **pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_glass"])
    n_panels = p.layout.modules * p.layout.rows * p.layout.cols
    pdc0 = n_panels * p.panel.pmax_w
    pdc = pvlib.pvsystem.pvwatts_dc(eff, tcell, pdc0, p.panel.tc_pmax_pct_per_c / 100)
    sl = p.solar
    derate = math.prod(1 - sl[k] for k in sl if k.startswith("dc_loss_"))
    pdc = pdc * derate
    # resistive loss in the string home runs, I^2 R per string
    e = p.electrical
    r_loop = 2 * (e.run_trench_ft + e.run_extra_ft + g.array_w / 12) / 1000 * e.r_ohm_per_kft
    i_string = p.panel.imp_a * eff / 1000
    p_wire = e.strings * i_string**2 * r_loop
    pdc_net = (pdc - p_wire).clip(lower=0)
    inv = p.inverter
    per_inv = pdc_net / inv.count
    pac = inv.count * pvlib.inverter.pvwatts(per_inv, inv.ac_max_w / inv.cec_efficiency, eta_inv_nom=inv.cec_efficiency)
    pac = pac.clip(lower=0)

    kwh = pac / 1000
    monthly = kwh.groupby(kwh.index.month).sum()
    out = P(
        tilt=tilt, azimuth=azimuth, dc_kw=pdc0 / 1000,
        annual_kwh=float(kwh.sum()),
        specific_yield=float(kwh.sum() / (pdc0 / 1000)),
        monthly_kwh=[float(monthly.get(i, 0.0)) for i in range(1, 13)],
        winter_kwh=float(monthly.loc[[12, 1, 2]].sum()),
        poa_front_kwh_m2=float(poa["poa_global"].sum() / 1000),
        rear_gain=float(rear.sum() / front.sum()),
        wiring_loss=float(p_wire.sum() / pdc.sum()),
        beam_blocked_share=float((dni.where(blocked, 0.0) * cosz).sum() / max((dni * cosz).sum(), 1e-9)),
        peak_ac_kw=float(pac.max() / 1000),
        ghi_kwh_m2=float(ghi.sum() / 1000),
        hourly_ac_kw=kwh,
    )
    return out


def tilt_sweep(p: P, tilts=range(10, 46, 5)) -> pd.DataFrame:
    rows = []
    for t in sorted(set(tilts) | {p.layout.tilt_deg}):  # the design tilt is always in the table
        r = simulate(p, tilt=t, shading=False)
        rows.append({"tilt_deg": t, "annual_kwh": r.annual_kwh, "winter_kwh": r.winter_kwh, "dec_kwh": r.monthly_kwh[11],
                         "jun_kwh": r.monthly_kwh[5], "specific_yield": r.specific_yield})
    df = pd.DataFrame(rows)
    df["annual_vs_best_pct"] = 100 * (df.annual_kwh / df.annual_kwh.max() - 1)
    df["winter_vs_best_pct"] = 100 * (df.winter_kwh / df.winter_kwh.max() - 1)
    return df


def azimuth_sweep(p: P, azimuths=(150, 165, 180, 195, 210)) -> pd.DataFrame:
    rows = [{"azimuth_deg": a, "annual_kwh": simulate(p, azimuth=a, shading=False).annual_kwh} for a in azimuths]
    df = pd.DataFrame(rows)
    df["vs_best_pct"] = 100 * (df.annual_kwh / df.annual_kwh.max() - 1)
    return df


def setback_sweep(p: P, setbacks=(30, 60, 100, 150)) -> pd.DataFrame:
    base = simulate(p, shading=False).annual_kwh
    rows = []
    for sb in setbacks:
        r = simulate(p, setback_ft=sb)
        rows.append({"setback_ft": sb, "annual_kwh": r.annual_kwh, "loss_pct": 100 * (1 - r.annual_kwh / base)})
    return pd.DataFrame(rows)


def row_shading_spacing_ft(p: P) -> float:
    """North-south spacing needed between two rows for no shading at winter-solstice 10:00-14:00."""
    g = geometry.build(p)
    t = pd.date_range("2021-12-21 10:00", "2021-12-21 14:00", freq="30min", tz=f"Etc/GMT{-p.site.utc_offset_h:+d}")
    sp = pvlib.solarposition.get_solarposition(t, p.site.latitude_deg, p.site.longitude_deg)
    rise = (g.z_high_edge - g.z_low_edge) / 12
    shadow = rise / np.tan(np.radians(sp["apparent_elevation"])) * np.cos(np.radians(sp["azimuth"] - 180))
    return float(shadow.max())
