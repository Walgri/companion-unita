# -*- coding: utf-8 -*-
"""Unum -- numbers with units.

Originally by Pierre Denis, version 04.00 (2000-2004), distributed under
the GNU General Public License v2 or later.  This is a maintained
in-house copy: a single self-contained file, ported to Python 3.

----------------------------------------------------------------------
LOCAL CHANGES vs upstream unum 04.00
----------------------------------------------------------------------
Read this before assuming any given line is "what Unum does".

Semantic changes
  1. Compare-to-zero.  A unum may be compared against a bare 0 / 0.0
     without units (`nsd < 0`).  This was ALREADY a local patch in the
     Python 2 copy and is preserved deliberately -- legacy/piledit.py
     relies on it in a dozen places (sign tests on N, Mz, My).
  2. VALUE_FORMAT is "% #.4G", not "%s".  Also a pre-existing local
     edit; the original comment said "originariamente era %s".
  3. __format__ added, so f"{x:.2f}" works per-use.  Upstream has only
     the class-level VALUE_FORMAT global, i.e. one format for every
     value in the program.
  4. THE RADIAN IS A BASE UNIT, not the dimensionless m/m of the SI.
     Upstream has `rad = _unit('rad', m / m, 'radian')`, so an angle
     normalises away to a bare number in RADIANS the moment it is
     consumed -- by float(), by a sum, by a comparison.  Measured
     consequences of the upstream definition:

         (11*DEG)/2          ->  5.500 [deg]   the symbol survives
         (11*DEG)/2 + 1.0    ->  1.096 []      SILENT, and wrong
         (11*DEG)/2 == 5.5   ->  False         SILENT, and surprising
         float((11*DEG)/2)   ->  0.09599       radians, not degrees

     That is not a dimensional error -- an angle IS dimensionless --
     it is a CONVERSION error, and a unit library exists to catch those
     too: the same angle has two different scalar values depending on
     whether you want degrees or radians.  The incident that motivated
     this: an empirical formula declared for degrees, written as
     `angolo / 30` instead of `angolo.asNumber(DEG) / 30`.  The radian
     representation got divided.  Wrong by 180/pi, with no warning.

     With rad as a base unit all four of those raise DimensionError,
     and `asNumber(DEG)` keeps working.  The price is that m/m is no
     longer an angle, so an angle born from a ratio -- arc/radius --
     must be promoted explicitly with `* RAD`.  A deflection ratio
     (span/250) stays a pure ratio, which is what it always was: under
     the upstream definition you could ask a deflection ratio for its
     value "in degrees" and get a plausible number back.

     See trig.py for the companion wrappers.

  5. Unum is now UNHASHABLE.  Defining __eq__ in Python 3 clears
     __hash__, and no real hash is supplied on purpose: an identity
     hash would make equal unums miss each other in a dict, silently.
     Nothing in the codebase hashes a unum; if something ever does, it
     raises TypeError loudly, which is the intended outcome.

Python 3 ports (behaviour preserved)
  5. __div__/__rdiv__  -> __truediv__/__rtruediv__ (kept under both
     names).  Without this every `N/mm**2` raises TypeError on py3.
  6. __cmp__ is gone in Python 3.  Replaced by _compare() plus the six
     rich-comparison methods, which keeps the logic in one place.
  7. dict.keys()[0] / dict.values()[0] -> list(...)[0]  (py3 views are
     not indexable).
  8. dict.has_key(k) -> k in dict.
  9. self._unit.items().sort() -> sorted(...).
 10. __long__ removed (no long type in py3).
 11. `conv is 0` -> isinstance-guarded `conv == 0`; the identity test
     against a literal emits a SyntaxWarning on modern Python.

Cosmetic
 12. Reindented from 3 spaces to 4, and staticmethod applied as a
     decorator.  Noted here so a large diff against upstream is not
     mistaken for a semantic change.
 13. The seven SI base units and the derived units this project needs
     are defined at the bottom of this file, replacing the upstream
     unum/units/ subpackage.  Upstream's Python-2-only unum/tools/ is
     dropped entirely.

 15. `empirica`, at the bottom, declares the units of a formula.  It
     covers a class of error that local change 4 CANNOT see: a value
     of the right dimension in the wrong unit.  `250 daN/cm2` handed to
     a formula written for MPa is dimensionally perfect and numerically
     wrong by a factor of ten -- no base unit, no checkNoUnit and no
     DimensionError can notice.  Folded in here rather than given its
     own module, for the same reason as change 13.  It is the first
     thing in this file to need an import (functools, inspect, both
     stdlib); the file had none before, which was incidental and not a
     design goal.
----------------------------------------------------------------------
"""

import functools
import inspect

__version__ = '04.00-local+angoli'


class Unum(object):
    """A number with units.

    Implements the arithmetic operators, unit consistency checking and
    string representation.
    """

    # -- string representation parameters ------------------------------

    UNIT_SEP = "."
    """separator between units"""

    UNIT_DIV_SEP = "/"
    """separator between numerator and denominator; if None, negative
    exponents are used instead"""

    UNIT_FORMAT = "[%s]"
    """output format string for the unit group"""

    UNIT_INDENT = " "
    """separator between value and units"""

    UNIT_HIDE_EMPTY = False
    """display unit-less unums as raw numbers, without UNIT_FORMAT"""

    UNIT_SORTING = True
    """sort units alphabetically when displayed"""

    VALUE_FORMAT = "% #.4G"
    """output format string for the value (local change 2)"""

    # -- error messages ------------------------------------------------

    ERR_UNIT = "%s incompatible with %s"
    ERR_EXP = "unit %s unexpected"
    ERR_BASIC = "%s not a basic unit"
    ERR_NOCONVERT = "%s has no conversion"
    ERR_DUPLICATE = "'%s' is already defined"

    AUTO_NORM = True
    """normalize units when displaying"""

    # -- exceptions ----------------------------------------------------

    class DimensionError(TypeError):
        """Raised for any dimension inconsistency."""

        def __init__(self, unit1, unit2=None):
            TypeError.__init__(self)
            self.unit1 = unit1
            self.unit2 = unit2

        def __str__(self):
            if self.unit2 is None:
                return Unum.ERR_EXP % self.unit1.strUnit()
            return Unum.ERR_UNIT % (self.unit1.strUnit(), self.unit2.strUnit())

    class UnumError(Exception):
        """Raised for any inconsistency except dimension's."""
        pass

    # -- internals -----------------------------------------------------

    _NO_UNIT = {}

    _unitTable = {}
    """key is the unit string, value is (conversion unum, level, name)"""

    __slots__ = ('_value', '_unit', '_normal')

    # -- constructors --------------------------------------------------

    def __init__(self, unit, value=1.0, conv=None, name=''):
        """unit  -- dict of {unit symbol: exponent}
        value -- a number
        conv  -- None if self is not a unit definition,
                 0 if self is a base unit,
                 or an equivalent unum if self is a derived unit
        name  -- full unit name, for base units
        """
        object.__init__(self)
        self._value = value
        self._unit = unit
        if conv is None:
            self._normal = False
        else:
            unit_key = list(unit.keys())[0]
            if unit_key in Unum._unitTable:
                raise Unum.UnumError(Unum.ERR_DUPLICATE % unit_key)
            self._normal = True
            if not isinstance(conv, Unum) and conv == 0:
                conv_unum = None
                level = 0
            else:
                if (value == 0) or len(unit) != 1 or list(unit.values())[0] != 1:
                    raise Unum.UnumError(Unum.ERR_BASIC % self)
                conv_unum = Unum.coerceToUnum(conv) / value
                level = conv_unum.maxLevel() + 1
                conv_unum._normal = True
            Unum._unitTable[unit_key] = conv_unum, level, name

    def copy(self, normalized=False):
        """Return a copy of self, normalized if asked."""
        res = Unum(self._unit.copy(), self._value)
        if normalized:
            res.normalize()
        return res

    def asUnit(self, other):
        """Return a new unum representing self in other's units.

        Raises DimensionError if the units are incompatible, UnumError
        if other is null or is not a basic unit.
        """
        other = Unum.coerceToUnum(other)
        if (other._value == 0) or (other != Unum(other._unit, 1)):
            raise Unum.UnumError(Unum.ERR_BASIC % other)
        s, o = self.matchUnits(other)
        res = Unum(other._unit, s._value / o._value)
        res._normal = True
        return res

    def replaced(self, u, conv_unum):
        """Return a new unum with unit u replaced by conv_unum.

        If u is absent from self, a copy of self is returned.
        """
        res = self.copy() * conv_unum ** self._unit[u]
        del res._unit[u]
        return res

    # -- persistence (required because of __slots__) -------------------

    def __getstate__(self):
        return (self._value, self._unit, self._normal)

    def __setstate__(self, state):
        self._value, self._unit, self._normal = state

    # -- normalization -------------------------------------------------

    def normalize(self, forDisplay=False):
        """Change self to an equivalent unum and return self.

        Units may be simplified through substitutions ruled by the
        _unitTable class attribute:
          rule 1 -- least different units
          rule 2 -- least substitutions
        If forDisplay is true, rule 1 gains an exception: one single
        unit is preferred to no unit.
        """
        best_l = len(self._unit)
        new_subst_unums = [({}, +self)]
        while new_subst_unums:
            subst_unums, new_subst_unums = new_subst_unums, []
            for subst_dict, subst_unum in subst_unums:
                for u, exp in subst_unum._unit.items():
                    conv_unum = Unum._unitTable[u][0]
                    if conv_unum is not None:
                        new_subst_dict = subst_dict.copy()
                        new_subst_dict[u] = exp + new_subst_dict.get(u, 0)
                        is_new = True
                        for subst_dict2, subst_unum2 in new_subst_unums:
                            if new_subst_dict == subst_dict2:
                                is_new = False
                                break
                        if is_new:
                            s = subst_unum.replaced(u, conv_unum)
                            new_subst_unums.append((new_subst_dict, s))
                            new_l = len(s._unit)
                            if new_l < best_l and not (forDisplay and new_l == 0
                                                       and best_l == 1):
                                self._value, self._unit = s._value, s._unit
                                best_l = new_l
        return self

    def fix(self):
        """Prevent implicit normalization on self; return self."""
        self._normal = True
        return self

    # -- checking ------------------------------------------------------

    def checkNoUnit(self):
        """Raise DimensionError if self has a unit."""
        if self._unit:
            raise Unum.DimensionError(self)

    def maxLevel(self):
        """Return the maximum level of self's units."""
        return max([0] + [Unum._unitTable[u][1] for u in self._unit.keys()])

    def matchUnits(self, other):
        """Return (self, other) expressed in a common unit.

        Uses by preference the units of whichever argument has the
        maximum level.  Raises DimensionError if incompatible.
        """
        if self._unit == other._unit:
            return self, other

        s = self.copy()
        o = other.copy()
        s_length, o_length = len(s._unit), len(o._unit)
        revert = (s_length > o_length
                  or (s_length == o_length and s.maxLevel() < o.maxLevel()))
        if revert:
            s, o = o, s
        target_unum = Unum(s._unit, 1)
        o /= target_unum
        o.normalize()
        if o._unit:
            raise Unum.DimensionError(self, other)
        o._unit = s._unit
        if revert:
            s, o = o, s
        return s, o

    # -- arithmetic ----------------------------------------------------

    def __add__(self, other):
        s, o = self.matchUnits(Unum.coerceToUnum(other))
        return Unum(s._unit, s._value + o._value)

    def __sub__(self, other):
        s, o = self.matchUnits(Unum.coerceToUnum(other))
        return Unum(s._unit, s._value - o._value)

    def __pos__(self):
        return Unum(self._unit, self._value)

    def __neg__(self):
        return Unum(self._unit, -self._value)

    def __mul__(self, other):
        other = Unum.coerceToUnum(other)
        if not self._unit:
            unit = other._unit
        elif not other._unit:
            unit = self._unit
        else:
            unit = self._unit.copy()
            for u, exp in other._unit.items():
                exp += unit.get(u, 0)
                if exp:
                    unit[u] = exp
                else:
                    del unit[u]
        return Unum(unit, self._value * other._value)

    def __truediv__(self, other):
        other = Unum.coerceToUnum(other)
        if not other._unit:
            unit = self._unit
        else:
            unit = self._unit.copy()
            for u, exp in other._unit.items():
                exp -= unit.get(u, 0)
                if exp:
                    unit[u] = -exp
                else:
                    del unit[u]
        return Unum(unit, self._value / other._value)

    __div__ = __truediv__
    """kept so old Python 2 call sites reading `x.__div__(y)` still work"""

    def __pow__(self, other):
        """Raise DimensionError if the exponent has a unit."""
        other = Unum.coerceToUnum(other)
        if other._value:
            other = other.copy(True)
            other.checkNoUnit()
            unit = self._unit.copy()
            for u in self._unit.keys():
                unit[u] *= other._value
        else:
            unit = Unum._NO_UNIT
        return Unum(unit, self._value ** other._value)

    def __abs__(self):
        return Unum(self._unit, abs(self._value))

    # -- comparison ----------------------------------------------------

    def _compare(self, other):
        """Return -1, 0 or 1 comparing self against other.

        Replaces Python 2's __cmp__ (local change 7).  Comparing against
        a bare zero is allowed and ignores units (local change 1) --
        legacy code sign-tests forces and moments as `nsd < 0`.

        Raises DimensionError if the units are incompatible and other is
        not zero.
        """
        if (not isinstance(other, Unum)) and float(other) == 0.0:
            a, b = self.asNumber(), other
        else:
            s, o = self.matchUnits(Unum.coerceToUnum(other))
            a, b = s._value, o._value
        return (a > b) - (a < b)

    def __eq__(self, other):
        return self._compare(other) == 0

    def __ne__(self, other):
        return self._compare(other) != 0

    def __lt__(self, other):
        return self._compare(other) < 0

    def __le__(self, other):
        return self._compare(other) <= 0

    def __gt__(self, other):
        return self._compare(other) > 0

    def __ge__(self, other):
        return self._compare(other) >= 0

    __hash__ = None
    """deliberately unhashable -- see local change 4"""

    # -- mixing unums with plain numbers -------------------------------

    def asNumber(self, other=None):
        """Return self's raw value, converted to other's units if given.

        Raises DimensionError if the units are incompatible, UnumError
        if other is null or is not a basic unit.
        """
        if other is None:
            return self.copy(True)._value
        if isinstance(other, Unum):
            if (other._value == 0) or (other != Unum(other._unit, 1)):
                raise Unum.UnumError(Unum.ERR_BASIC % other)
            s, o = self.matchUnits(other)
            return s._value / o._value
        s = self.copy(True)
        s.checkNoUnit()
        return s._value / other

    def __complex__(self):
        return complex(self.asNumber(1))

    def __int__(self):
        return int(self.asNumber(1))

    def __float__(self):
        return float(self.asNumber(1))

    def __radd__(self, other):
        return Unum.coerceToUnum(other).__add__(self)

    def __rsub__(self, other):
        return Unum.coerceToUnum(other).__sub__(self)

    def __rmul__(self, other):
        return Unum.coerceToUnum(other).__mul__(self)

    def __rtruediv__(self, other):
        return Unum.coerceToUnum(other).__truediv__(self)

    __rdiv__ = __rtruediv__

    def __rpow__(self, other):
        return Unum.coerceToUnum(other).__pow__(self)

    # -- indexable values ----------------------------------------------

    def __getitem__(self, index):
        return Unum(self._unit, self._value[index])

    def __setitem__(self, index, value):
        self._value[index] = Unum.coerceToUnum(value).asNumber(
            Unum(self._unit, 1.0))

    def __len__(self):
        return len(self._value)

    # -- string representation -----------------------------------------

    def strUnit(self):
        """Return a string representing the unum's unit."""

        def fmt(exp):
            return '' if exp == 1 else str(exp)

        num, den = '', ''
        units = self._unit.items()
        units = sorted(units) if Unum.UNIT_SORTING else list(units)
        for u, exp in units:
            if exp > 0 or not Unum.UNIT_DIV_SEP:
                if num:
                    num += Unum.UNIT_SEP
                num += u + fmt(exp)
            else:
                if den:
                    den += Unum.UNIT_SEP
                den += u + fmt(-exp)
        if den:
            den = Unum.UNIT_DIV_SEP + den
            if not num:
                num = '1'
        if not num and Unum.UNIT_HIDE_EMPTY:
            return ''
        return Unum.UNIT_FORMAT % (num + den)

    def _normalizeForDisplay(self):
        """Normalize in place if AUTO_NORM is set and self is not normal.

        The str() request is the best trigger to normalize, which is why
        this side effect exists at all: it avoids needless work earlier.
        """
        if Unum.AUTO_NORM and not self._normal:
            self.normalize(True)
            self._normal = True

    def __str__(self):
        self._normalizeForDisplay()
        return (Unum.VALUE_FORMAT % self._value
                + Unum.UNIT_INDENT + self.strUnit())

    def __repr__(self):
        return str(self)

    def __format__(self, spec):
        """Format the value per spec, keeping the unit suffix.

        Local change 3.  f"{m:.2f}" -> "145.30 [kNm]".  An empty spec
        falls back to str(self), i.e. the VALUE_FORMAT global.
        """
        if not spec:
            return str(self)
        self._normalizeForDisplay()
        return (format(self._value, spec)
                + Unum.UNIT_INDENT + self.strUnit())

    def converted(self):
        """Return self converted following _unitTable.

        Raises UnumError if self's unit is not unique or has no
        conversion.
        """
        if len(self._unit) != 1:
            raise Unum.UnumError(Unum.ERR_NOCONVERT % (+self).fix())
        u = list(self._unit.keys())[0]
        conv = Unum._unitTable[u][0]
        if conv is None:
            raise Unum.UnumError(Unum.ERR_NOCONVERT % self)
        return self.replaced(u, conv).fix()

    # -- static methods ------------------------------------------------

    @staticmethod
    def unit(symbol, conv=0, name=''):
        """Define a new unit named symbol.

        A base unit if conv is 0, otherwise a derived unit equal to conv.
        """
        return Unum({symbol: 1}, 1.0, conv, name)

    @staticmethod
    def reset(unitTable=None):
        """Set the unit table, or empty it if unitTable is None."""
        Unum._unitTable = {} if unitTable is None else unitTable

    @staticmethod
    def getUnitTable():
        """Return a copy of the unit table."""
        return Unum._unitTable.copy()

    @staticmethod
    def coerceToUnum(value):
        """Return value if it is a unum, else a unit-less unum of it."""
        if isinstance(value, Unum):
            return value
        return Unum(Unum._NO_UNIT, value)


# == SI units =========================================================
# Folded in from the upstream unum/units/ subpackage (local change 13).
# Only what this project needs; add more here if a consumer requires it.
#
# Identifiers match the symbol exactly, which is how modern Unum names
# them.  The old all-caps convention (M, KG, PA) is not used.

_unit = Unum.unit

# base units (source: http://physics.nist.gov/cuu/Units/units.html)
m = _unit('m', 0, 'meter')
kg = _unit('kg', 0, 'kilogram')
s = _unit('s', 0, 'second')

# derived units
rad = _unit('rad', 0, 'radian')   # base unit, NOT m/m -- local change 14
N = _unit('N', m * kg / s ** 2, 'newton')
Pa = _unit('Pa', N / m ** 2, 'pascal')

del _unit


# == empirica =========================================================
# Local change 15.  Folded in here rather than given its own module,
# for the same reason as the SI units above.


def empirica(out_unit=None, **in_units):
    """Dichiara le unità di ingresso e di uscita di una formula empirica.

    Una formula di normativa non è dimensionalmente omogenea: i suoi
    coefficienti presuppongono un'unità.  `0.30 * fck**(2/3)` vale
    2.565 MPa se fck è in MPa, e 11.9 se qualcuno passa lo stesso
    valore scritto in daN/cm2.  I due ingressi hanno la STESSA
    dimensione, quindi nessun controllo dimensionale può accorgersene:
    è un errore di conversione, non di dimensione.

        @empirica(out_unit=MPa, fck=MPa)
        def fctm(fck):
            return 0.30 * fck ** (2.0 / 3.0)

        fctm(25 * MPa)           ->  2.565 [MPa]
        fctm(250 * daN / cm2)    ->  2.565 [MPa]   convertito
        fctm(25)                 ->  TypeError     numero nudo

    Dentro la funzione ogni parametro è un `float` nell'unità
    dichiarata, quindi l'aritmetica è quella naturale della formula.
    Il risultato esce moltiplicato per `out_unit`, cioè già protetto.

    Un parametro che è davvero un numero puro si dichiara `None`, e
    viene passato per `float()`: se arriva un unum con unità, solleva.

    **Ogni parametro va dichiarato**, e i nomi si controllano al
    momento della decorazione, non della chiamata: una dichiarazione
    sbagliata si vede all'import e non al primo uso.

    ## Dove non si usa

    Nel motore a `unita_float` i valori sono numeri nudi, e qui vengono
    rifiutati per progetto -- è proprio il controllo.  Tollerarli
    vorrebbe dire togliere la protezione, cioè togliere il decoratore.
    Questa funzione appartiene al mondo di `trig`: calcoli a mano e
    codice che gira solo su Unum.

    E come `trig`, protegge le formule DICHIARATE.  Una formula scritta
    in linea non la vede nessuno: quella la protegge il radiante unità
    di base (local change 4), che viaggia coi valori.  I due presidi
    sono complementari, e nessuno dei due contiene l'altro.
    """
    def deco(f):
        firma = inspect.signature(f)
        parametri = firma.parameters

        varie = [p.name for p in parametri.values()
                 if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
        if varie:
            raise Unum.UnumError(
                "@empirica su %s(): *args/**kwargs non si possono "
                "dichiarare (%s)" % (f.__name__, ", ".join(varie)))

        muti = [n for n in parametri if n not in in_units]
        inventati = sorted(n for n in in_units if n not in parametri)
        if muti or inventati:
            raise Unum.UnumError(
                "@empirica su %s(): parametri non dichiarati %s, "
                "dichiarati e inesistenti %s"
                % (f.__name__, muti or "nessuno", inventati or "nessuno"))

        @functools.wraps(f)
        def involucro(*args, **kwargs):
            legati = firma.bind(*args, **kwargs)
            legati.apply_defaults()
            numeri = {}
            for nome, valore in legati.arguments.items():
                voluta = in_units[nome]
                if voluta is None:
                    numeri[nome] = float(valore)
                elif isinstance(valore, Unum):
                    numeri[nome] = valore.asNumber(voluta)
                else:
                    raise TypeError(
                        "%s(): %s atteso in %s, ricevuto il numero nudo %r"
                        % (f.__name__, nome, voluta.strUnit(), valore))
            risultato = f(**numeri)
            return risultato if out_unit is None else risultato * out_unit

        return involucro
    return deco
