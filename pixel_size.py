"""
TXM effective-pixel-size calculator.

Reproduces the calculation done by optics_calc.py for a quick CLI / import
use without launching the GUI. Returns the size of one detector pixel
projected back onto the sample plane (i.e. the resolution-limiting pixel
size of the imaging system, ignoring optical resolution).

The chain of magnifications:

    1. wavelength      λ [nm]     = hc / E[eV]                     (hc = 1239.84198 eV·nm)
    2. ZP focal length f [mm]     = D_zp [μm] · Δr_n [nm] / λ [nm] · 1e-3
    3. ZP magnification           M_zp  = D[mm] / f[mm]
    4. Total magnification        M_tot = M_zp · M_opt
    5. Pixel on chip after bin    p_chip [μm] = p_cam · binning
    6. Effective pixel at sample  p_eff [nm]  = p_chip · 1000 / M_tot

So compactly:

    p_eff [nm]  =  (p_cam · binning · 1000) / ((D / f) · M_opt)

Source of truth: optics_calc.py lines 1325-1337.
"""

HC_EV_NM = 1239.84198  # eV·nm


def zp_focal_length_mm(energy_eV: float, zp_diameter_um: float,
                       drn_nm: float, mono_offset_eV: float = 0.0) -> float:
    """Thin-lens zone-plate focal length at the given energy.

    Parameters
    ----------
    energy_eV       : photon energy [eV]
    zp_diameter_um  : zone-plate diameter [μm]
    drn_nm          : outermost-zone width Δr_n [nm]
    mono_offset_eV  : mono offset (E_true = E - mono_offset) [eV]

    Returns
    -------
    f [mm]
    """
    e = energy_eV - mono_offset_eV
    if e <= 0:
        raise ValueError(f"effective energy must be > 0, got {e}")
    wavelength_nm = HC_EV_NM / e
    return zp_diameter_um * 1000.0 * drn_nm / wavelength_nm * 1e-6


def effective_pixel_nm(*, energy_eV: float,
                       zp_diameter_um: float,
                       drn_nm: float,
                       camera_distance_mm: float,
                       camera_pixel_um: float,
                       binning: int = 1,
                       optical_magnification: float = 1.0,
                       mono_offset_eV: float = 0.0) -> dict:
    """Effective pixel size at the sample plane.

    All keyword-only to avoid argument-order mistakes. Returns every
    intermediate value so you can print the full chain.

    Returns
    -------
    dict with keys:
        wavelength_nm, focal_length_mm, zp_magnification,
        total_magnification, chip_pixel_um, effective_pixel_nm
    """
    wavelength_nm = HC_EV_NM / (energy_eV - mono_offset_eV)
    focal_mm = zp_focal_length_mm(energy_eV, zp_diameter_um, drn_nm,
                                   mono_offset_eV)
    M_zp  = camera_distance_mm / focal_mm
    M_tot = M_zp * optical_magnification
    chip_um = camera_pixel_um * binning
    p_eff_nm = chip_um * 1000.0 / M_tot
    return {
        "wavelength_nm":       wavelength_nm,
        "focal_length_mm":     focal_mm,
        "zp_magnification":    M_zp,
        "total_magnification": M_tot,
        "chip_pixel_um":       chip_um,
        "effective_pixel_nm":  p_eff_nm,
    }


def _demo():
    """Worked example — matches the README walkthrough."""
    out = effective_pixel_nm(
        energy_eV             = 8000,
        zp_diameter_um        = 300,
        drn_nm                = 30,
        camera_distance_mm    = 3500,
        camera_pixel_um       = 3.45,
        binning               = 2,
        optical_magnification = 5,
    )
    print("Inputs:")
    print(f"  E = 8000 eV  ZP D=300 μm Δr_n=30 nm  D=3500 mm  "
          f"p_cam=3.45 μm  bin=2  M_opt=5×")
    print()
    print("Calculated:")
    for k, v in out.items():
        print(f"  {k:22s}  {v:12.4f}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(
        description="TXM effective-pixel-size calculator (CLI)")
    ap.add_argument("--energy", type=float, default=8000,
                    help="photon energy [eV]")
    ap.add_argument("--zp-diameter", type=float, default=300,
                    help="zone plate diameter [μm]")
    ap.add_argument("--drn", type=float, default=30,
                    help="outermost zone width Δr_n [nm]")
    ap.add_argument("--camera-distance", type=float, default=3500,
                    help="ZP-to-detector distance [mm]")
    ap.add_argument("--camera-pixel", type=float, default=3.45,
                    help="camera native pixel size [μm]")
    ap.add_argument("--binning", type=int, default=1)
    ap.add_argument("--optical-magnification", type=float, default=1.0)
    ap.add_argument("--mono-offset", type=float, default=0.0,
                    help="mono offset [eV] (E_true = E - offset)")
    ap.add_argument("--demo", action="store_true",
                    help="run the bundled worked example")
    args = ap.parse_args()

    if args.demo:
        _demo()
        raise SystemExit(0)

    out = effective_pixel_nm(
        energy_eV             = args.energy,
        zp_diameter_um        = args.zp_diameter,
        drn_nm                = args.drn,
        camera_distance_mm    = args.camera_distance,
        camera_pixel_um       = args.camera_pixel,
        binning               = args.binning,
        optical_magnification = args.optical_magnification,
        mono_offset_eV        = args.mono_offset,
    )
    for k, v in out.items():
        print(f"{k:22s}  {v:.4f}")
