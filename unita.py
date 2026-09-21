# -*- coding: utf-8 -*-
"""Unità di misura -- the CHECKING backend.

This is one of two interchangeable unit backends.  Both define exactly
the same names; the difference is what those names are:

    unita.py        Unum objects  -> dimensional checking, ~56x slower
    unita_float.py  plain floats  -> production speed, no checking

Engine formulas are written once, against a `u` parameter that is one of
these two modules.  See section 8 of REWRITE_PLAN.md.

    def modulo_elastico(rck, u):
        return 22000 * (fcm(rck, u) / (10*u.MPa))**0.3 * u.MPa

Naming: identifiers match the unit symbol exactly (`cm`, `daN`, `MPa`),
not the old all-caps convention.  In code they always carry the `u.`
prefix, so they cannot collide with a local variable; in the GUI edit
boxes they appear spelled the way an engineer writes them.

Four identifiers cannot equal their symbol and are spelled out instead:

    inch    symbol 'in'      -- `in` is a Python keyword
    minute  symbol 'min'     -- `min` is a Python builtin
    hr      symbol 'h'
    day     symbol 'd'

Squared and cubed units are `cm2` / `cm3`, not `cm²` / `cm³`, because
the superscripts are not on the keyboard and these names get typed.
"""

from math import pi

from unum import Unum, m, s, rad, N, Pa

unit = Unum.unit

# -- lunghezze --------------------------------------------------------
cm = unit('cm', 0.01 * m, 'centimetro')
mm = unit('mm', 0.001 * m, 'millimetro')

# -- forze ------------------------------------------------------------
daN = unit('daN', 10 * N, 'decanewton')
kN = unit('kN', 1000 * N, 'kilonewton')
MN = unit('MN', 1000000 * N, 'meganewton')

# -- tensioni ---------------------------------------------------------
kPa = unit('kPa', 1000 * Pa, 'kilopascal')
MPa = unit('MPa', 1000000 * Pa, 'megapascal')

# -- aree -------------------------------------------------------------
m2 = unit('m2', m ** 2, 'metro quadro')
cm2 = unit('cm2', cm ** 2, 'centimetro quadro')
mm2 = unit('mm2', mm ** 2, 'millimetro quadro')

# -- volumi -----------------------------------------------------------
m3 = unit('m3', m ** 3, 'metro cubo')
cm3 = unit('cm3', cm ** 3, 'centimetro cubo')
mm3 = unit('mm3', mm ** 3, 'millimetro cubo')

# -- momenti ----------------------------------------------------------
kNm = unit('kNm', kN * m, 'kilonewton per metro')
daNm = unit('daNm', daN * m, 'decanewton per metro')
daNcm = unit('daNcm', daN * cm, 'decanewton per centimetro')
Nmm = unit('Nmm', N * mm, 'newton per millimetro')

# -- angoli -----------------------------------------------------------
deg = unit('°', pi / 180 * rad, 'grado')
arcmin = unit("'", deg / 60, 'primo')
arcsec = unit("''", arcmin / 60, 'secondo')
giro = unit('giro', 360 * deg, 'giro')

# -- tempo ------------------------------------------------------------
minute = unit('min', 60 * s, 'minuto')
hr = unit('h', 60 * minute, 'ora')
day = unit('d', 24 * hr, 'giorno')

# -- unità anglosassoni -----------------------------------------------
inch = unit('in', 2.54 * cm, 'inch')
ft = unit('ft', 0.3048 * m, 'foot')
oz = unit('oz', 0.2780139 * N, 'ounce force')
lb = unit('lb', 4.44822162 * N, 'pound force')
kip = unit('kip', 1000 * lb, 'kip')
psi = unit('psi', 6894.757293168 * Pa, 'pound per square inch')

del unit

# -- tolleranze -------------------------------------------------------
# Dimensional, so that iterative formulas can compare against them
# directly.  Deliberately NOT in __all__: nobody types a tolerance into
# an edit box.
TOL_LUNG = 1e-9 * cm


# == the edit-box vocabulary ==========================================
#
# __all__ is not a star-import shield -- nothing star-imports this
# module.  It is the single declared list of names an engineer may type
# into a GUI field.  Export a unit here and it becomes typeable; that is
# the only list, so there is no second one to forget.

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

NAMESPACE = {nome: globals()[nome] for nome in __all__}
"""What `valuta` may resolve.  Built from __all__, never inherited."""


def valuta(testo):
    """Evaluate a units expression typed by the user.

    Used for the GUI edit boxes, where an engineer writes `14*mm` or
    `[12*mm, 14*mm, 16*mm]` -- bare names, no `u.` prefix.

    The namespace is built explicitly rather than inherited from module
    globals, so a typo names nothing and raises NameError instead of
    resolving to something surprising.  With __builtins__ emptied there
    is no fallback either.

    >>> valuta('14*mm')
     14.00 [mm]
    >>> valuta('14*cmm')
    Traceback (most recent call last):
    NameError: name 'cmm' is not defined
    """
    return eval(testo, {"__builtins__": {}}, NAMESPACE)
