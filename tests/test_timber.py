"""NDS 2018 implementations against published table values and hand calculations."""

import math

import pytest

from canopy import timber


@pytest.mark.parametrize(
    "d, lm, ls, double, table_z",
    [
        (0.5, 1.5, 1.5, False, 530),   # NDS Table 12A, Southern Pine, Z parallel
        (0.625, 1.5, 1.5, False, 660),
        (0.5, 3.5, 1.5, True, 1320),   # NDS Table 12F
        (0.625, 3.5, 1.5, True, 1870),
    ],
)
def test_bolt_values_match_nds_tables(d, lm, ls, double, table_z):
    assert timber.bolt_z(d, lm, ls, 0, 0, double).z == pytest.approx(table_z, rel=0.015)


def test_bolt_perpendicular_is_weaker_than_parallel():
    par = timber.bolt_z(0.75, 7.5, 3.5, 0, 0, True).z
    perp = timber.bolt_z(0.75, 7.5, 3.5, 90, 0, True).z
    assert perp < par


def test_bolt_allowable_applies_duration_and_wet_service():
    z = timber.bolt_z(0.75, 7.5, 3.5, 0, 0, True).z
    assert timber.bolt_allow(0.75, 7.5, 3.5, 0, 0, True, cd=1.6, n=2) == pytest.approx(2 * z * 1.6 * 0.7)


def test_nail_value_matches_nds_table():
    # NDS Table 12N, common nails in Southern Pine, 1-1/2 in side member: 16d = 154 lb, 10d = 128 lb
    assert timber.nail_z(0.162, 1.5, 3.5).z == pytest.approx(154, abs=2)
    assert timber.nail_z(0.148, 1.5, 3.0).z == pytest.approx(128, abs=2)


def test_group_action_factor():
    assert timber.group_action(0.75, 1, 3.0, 1e8, 1e8) == 1.0
    # NDS Table 11.3.6A (D = 1 in, s = 4 in, E = 1.4e6 psi), As/Am = 0.5, As = 5 in2: 4 in a row = 0.84
    assert timber.group_action(1.0, 4, 4.0, 1.4e6 * 10, 1.4e6 * 5) == pytest.approx(0.84, abs=0.01)
    assert 0.97 < timber.group_action(0.75, 3, 2.75, 1.2e6 * 56, 1.4e6 * 33) < 1.0


def test_notched_shear_and_torsion_hand():
    # 2x12 notched 1.5 in at the bearing: V = 2/3 Fv' b dn (dn/d)^2
    fv = timber.adjusted("2x12", 1.6).fv
    assert timber.notched_shear_allow("2x12", 1.6, 1.5) == pytest.approx(2 / 3 * fv * 1.5 * 9.75 * (9.75 / 11.25) ** 2)
    assert timber.torsion_stress("8x8", 10000) == pytest.approx(10000 / (0.208 * 7.5**3))  # square section


def test_lag_withdrawal_hand():
    # W = 1800 G^1.5 D^0.75 = 307 lb/in for a 5/16 in lag in Southern Pine (G = 0.55)
    w = 1800 * 0.55**1.5 * 0.3125**0.75
    assert w == pytest.approx(307, abs=1)
    assert timber.lag_withdrawal(0.3125, 3.0, cd=1.6) == pytest.approx(w * 3.0 * 1.6 * 0.7)


def test_column_stability_hand():
    # NDS 3.7.1 with c = 0.8: Fc* = 1000 psi, Emin = 440000 psi, le/d = 20
    fce = 0.822 * 440000 / 20**2
    r = fce / 1000
    cp = (1 + r) / 1.6 - math.sqrt(((1 + r) / 1.6) ** 2 - r / 0.8)
    got_cp, got_fce = timber.column_stability(1000, 440000, 20)
    assert got_fce == pytest.approx(fce)
    assert got_cp == pytest.approx(cp)
    assert 0 < got_cp < 1


def test_simple_bending_check_hand():
    # One 2x12 with full lateral support, M = 20,000 lb-in, normal duration.
    s = timber.section("2x12")
    assert s.sx == pytest.approx(1.5 * 11.25**2 / 6)
    adj = timber.adjusted("2x12", 1.0)
    out = timber.member_check("2x12", 1, 1.0, mx=20000.0)
    assert out.ratio == pytest.approx((20000 / s.sx) / adj.fb, rel=1e-6)


def test_overloaded_column_reports_failure_not_an_exception():
    out = timber.member_check("4x4", 1, 1.0, axial=50000.0, le_x=120.0, le_y=120.0)
    assert out.ratio > 1.0


def test_shear_at_a_connection_hand():
    """NDS 3.4.3.3 on an 8x8 (7.5 x 7.5 in), Fv = 165 psi (CM = 1.0 for timbers), CD = 1.6: F'v = 264 psi."""
    # rule (a), within 5d of the end: 2/3 x 264 x 7.5 x 3.75 x (3.75/7.5)^2
    assert timber.connection_shear_allow("8x8", 1.6, 3.75, True) == pytest.approx(1237.5, rel=1e-3)
    assert timber.connection_shear_allow("8x8", 1.6, 4.5, True) == pytest.approx(2138.4, rel=1e-3)
    # rule (b), away from the end: 2/3 x 264 x 7.5 x 3.75
    assert timber.connection_shear_allow("8x8", 1.6, 3.75, False) == pytest.approx(4950.0, rel=1e-3)
    # plies add
    one = timber.connection_shear_allow("2x12", 1.6, 7.125, False)
    assert timber.connection_shear_allow("2x12", 1.6, 7.125, False, plies=3) == pytest.approx(3 * one)


def test_row_spacing_for_load_across_the_grain():
    """NDS Table 12.5.1D with D = 3/4 in."""
    assert timber.row_spacing_min(0.75, 7.5, 1.5) == pytest.approx(2.5 * 0.75)            # l/D = 2
    assert timber.row_spacing_min(0.75, 7.5, 3.0) == pytest.approx((5 * 3.0 + 7.5) / 8)   # l/D = 4
    assert timber.row_spacing_min(0.75, 7.5, 7.0) == pytest.approx(5 * 0.75)              # l/D >= 6


def test_biaxial_bending_without_axial_load_hand():
    """NDS 3.9.2 with no axial load: the weak-axis term is magnified as the strong-axis stress nears the rolling-over
    stress. Three 2x12 plies, 44 in between rafters, wind duration; stability first for the 4.5 in piece, then one ply."""
    f = timber.adjusted("2x12", 1.6)
    mx, my = 33690.0, 11210.0
    fb1, fb2 = mx / (4.5 * 11.25**2 / 6), my / (3 * 11.25 * 1.5**2 / 6)
    fby = f.fb * f.cfu * 1.15
    one = timber.member_check("2x12", 3, 1.6, mx=mx, my=my, lu_x=44.0, cr=1.15)
    assert one.ratio == pytest.approx(fb1 / (f.fb * 1.15 * one.cl) + fb2 / fby, rel=2e-3)  # one piece: magnifier is 1.00
    ply = timber.member_check("2x12", 3, 1.6, mx=mx, my=my, lu_x=44.0, cr=1.15, stability_b=1.5)
    fbe = 1.20 * f.emin / (2.06 * 44.0 * 11.25 / 1.5**2)  # lu / d = 3.9, so le = 2.06 lu
    assert ply.cl == pytest.approx(0.760, abs=2e-3)
    assert ply.ratio == pytest.approx(fb1 / (f.fb * 1.15 * ply.cl) + fb2 / (fby * (1 - (fb1 / fbe) ** 2)), rel=1e-9)
    assert ply.ratio == pytest.approx(0.923, abs=2e-3)


def test_compression_alone_reports_the_stress_ratio_not_its_square():
    chk = timber.member_check("4x6", 1, 1.6, axial=3000.0, le_x=89.0, le_y=89.0)
    assert chk.ratio == pytest.approx(chk.fc / chk.fc_allow)
    assert 0 < chk.ratio < 1
