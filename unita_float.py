# -*- coding: utf-8 -*-
"""Unità di misura -- the FAST backend.

The float twin of unita.py.  Same names, same meanings, no Unum objects
and therefore no dimensional checking and no allocation in the inner
loops.  See unita.py for how the two are used.

THE BASE IS cm, daN, s, rad.  Only those four are 1.0.  Every other name
keeps its conversion factor into that base -- `MPa` is 10.0 because a
megapascal is 10 daN/cm², `mm` is 0.1 because a millimetre is a tenth of
a centimetre.  This module is a conversion table with the base pinned to
one; it is NOT a module of ones, and reading it as one is the single
easiest way to break it.

The base is cm/daN because ver_sle_slu is, in its own words, "tarato per
daN e cm".  That boundary cannot move, so everything else moved to it.

Every value below was derived by asking Unum itself to convert 1 unit
into the base (`(1*MPa).asNumber(daN/cm2)`), not by hand.  The literals
here are the exact values; the derivation rounds some of them
(1e5 came back as 100000.00000000001).  tests/test_unita.py re-derives
all of them and fails if any drifts.
"""

from math import pi

# -- lunghezze --------------------------------------------------------
m = 100.0
cm = 1.0
mm = 0.1

# -- forze ------------------------------------------------------------
N = 0.1
daN = 1.0
kN = 100.0
MN = 100000.0

# -- tensioni ---------------------------------------------------------
Pa = 1e-05
kPa = 0.01
MPa = 10.0

# -- aree -------------------------------------------------------------
m2 = 10000.0
cm2 = 1.0
mm2 = 0.01

# -- volumi -----------------------------------------------------------
m3 = 1000000.0
cm3 = 1.0
mm3 = 0.001

# -- momenti ----------------------------------------------------------
kNm = 10000.0
daNm = 100.0
daNcm = 1.0
Nmm = 0.01

# -- angoli -----------------------------------------------------------
rad = 1.0
deg = pi / 180
arcmin = pi / 10800
arcsec = pi / 648000
giro = 2 * pi

# -- tempo ------------------------------------------------------------
s = 1.0
minute = 60.0
hr = 3600.0
day = 86400.0

# -- unità anglosassoni -----------------------------------------------
inch = 2.54
ft = 30.48
oz = 0.02780139
lb = 0.444822162
kip = 444.822162
psi = 0.06894757293168

# -- tolleranze -------------------------------------------------------
# Plain number here, dimensional in unita.py -- which is exactly why
# formulas must compare against u.TOL_LUNG rather than a bare literal.
TOL_LUNG = 1e-9

__all__ = [
    'm', 'cm', 'mm',
    'N', 'daN', 'kN', 'MN',
    'Pa', 'kPa', 'MPa',
    'm2', 'cm2', 'mm2',
    'm3', 'cm3', 'mm3',
    'kNm', 'daNm', 'daNcm', 'Nmm',
    'rad', 'deg', 'arcmin', 'arcsec', 'giro',
    's', 'minute', 'hr', 'day',
    'inch', 'ft', 'oz', 'lb', 'kip', 'psi',
]

# NOTE: there is deliberately no `valuta` here.  GUI input is always
# parsed as Unum, whatever the engine backend is set to -- the checkbox
# chooses the engine, not the meaning of an input field.  The view calls
# unita.valuta directly, never u.valuta.
