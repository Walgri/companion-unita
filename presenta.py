# -*- coding: utf-8 -*-
"""Presentazione dei valori: da quantità interna a testo per l'utente.

In the float backend a stored value is a bare number in the cm/daN base:
a moment of 145.3 kNm is held as 1453000.0.  Formatting it directly
gives an unreadable number with no unit, so NOTHING user-facing may
format an engine value straight -- it goes through mostra().

The idiom is the numericalunits one, `valore / unità`, wrapped in
float() so it collapses the same way in both backends:

    float backend   1453000.0 / 10000.0            -> 145.3
    Unum backend    (145.3 kNm) / (1 kNm)          -> dimensionless
                    float(...)                     -> 145.3

so this module never branches on which backend is live.

THE KEY AND THE LABEL ARE TWO DIFFERENT THINGS.  `um` is looked up with
getattr(), so it has to be a Python identifier; the symbol that gets
printed does not.  For 28 of the 35 units the two coincide and nothing
is needed.  For the other seven they differ -- 'deg' is written '°',
'hr' is written 'h' -- and SIMBOLI below holds the symbol.  Using `um`
for both jobs is what made those seven print their own name.

A fraction can only ever be printed this way: 'kN/m3' cannot be an
attribute name, so such a unit is declared in unita.py under an
identifier ('kN_m3') and given its real symbol here.  Unum itself has no
such limitation -- it prints [kN/m3] correctly -- the constraint is
getattr(), which is ours.

A note on how much checking this gives you.  With the Unum backend a
unit of the WRONG DIMENSION is caught -- asking for a moment in MPa
leaves [m3] behind and float() refuses it.  But the dimensionless family
is NOT protected: a utilisation ratio asked for in 'deg' silently comes
back scaled by 180/pi.  That is why dimensionless fields must be
declared with um=None below rather than being given a unit name.  Note
that the label is an ASSERTION BY THE CALLER, not a measurement: mostra
prints the unit that was asked for, so a value that has lost its units
still comes out labelled.
"""

import unita_float


SIMBOLI = {
    'deg': '°',
    'arcmin': "'",
    'arcsec': "''",
    'minute': 'min',
    'hr': 'h',
    'day': 'd',
    'inch': 'in',
}
"""Identificatore -> simbolo, solo dove i due non coincidono.

Everything absent from here prints under its own name, which is right
for the other 28 units.

Areas and volumes stay ASCII ('cm2', not 'cm²'): the reports go out as
plain text and into MicroStation, and the legacy wrote 'cm2' and
'N/mm2' too.  User's decision, 2026-09-21.

test_presenta.py checks this table against Unum's own symbols, so a unit
added to unita.py whose symbol is not its identifier fails the suite
until it is listed here.
"""


def mostra(valore, um=None, u=unita_float, dec=2):
    """Formatta un valore per l'utente.

    um  nome dell'unità voluta ('kNm', 'MPa', 'cm'), oppure None per i
        numeri adimensionali (rapporti di sfruttamento, coefficienti).
    """
    if um is None:
        return "%.*f" % (dec, float(valore))
    return "%.*f %s" % (dec, float(valore / getattr(u, um)),
                        SIMBOLI.get(um, um))


def numero(valore, um=None, u=unita_float):
    """Come mostra(), ma restituisce il numero invece del testo.

    For JSON output and for the report writer, which does its own
    column formatting.  No label, so SIMBOLI does not come into it.
    """
    if um is None:
        return float(valore)
    return float(valore / getattr(u, um))
