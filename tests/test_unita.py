# -*- coding: utf-8 -*-
"""Tests for the two unit backends.

Run from the repo root:  python -m unittest discover -s tests
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unita
import unita_float
from unum import Unum


# Which base each family converts into.  cm/daN/s/rad, per unita_float.
def _basi():
    u = unita
    return {
        'lunghezza': u.cm,
        'forza': u.daN,
        'tensione': u.daN / u.cm2,
        'area': u.cm2,
        'volume': u.cm3,
        'momento': u.daN * u.cm,
        'angolo': u.rad,
        'tempo': u.s,
    }


FAMIGLIE = [
    ('lunghezza', ['m', 'cm', 'mm', 'inch', 'ft']),
    ('forza', ['N', 'daN', 'kN', 'MN', 'oz', 'lb', 'kip']),
    ('tensione', ['Pa', 'kPa', 'MPa', 'psi']),
    ('area', ['m2', 'cm2', 'mm2']),
    ('volume', ['m3', 'cm3', 'mm3']),
    ('momento', ['kNm', 'daNm', 'daNcm', 'Nmm']),
    ('angolo', ['rad', 'deg', 'arcmin', 'arcsec', 'giro']),
    ('tempo', ['s', 'minute', 'hr', 'day']),
]


class TestFattoriDiConversione(unittest.TestCase):
    """Every float twin must equal Unum's own conversion into the base.

    This is the test that catches a wrong *definition*, which the
    differential engine test structurally cannot: if both backends carry
    the same wrong constant they agree with each other perfectly.  An
    early proof of concept had MPa = 10.19716213 (the kgf/cm² factor)
    in both faces and the differential test reported success.

    Tolerance is relative here, unlike the engineering quantities
    elsewhere in the suite: these are the same number computed two ways,
    so they should agree to machine precision, and the values span
    1e-5 to 1e6.
    """

    def test_ogni_fattore(self):
        basi = _basi()
        for famiglia, nomi in FAMIGLIE:
            base = basi[famiglia]
            for nome in nomi:
                with self.subTest(unita=nome):
                    atteso = (1 * getattr(unita, nome)).asNumber(base)
                    ottenuto = getattr(unita_float, nome)
                    self.assertAlmostEqual(
                        ottenuto, atteso,
                        delta=abs(atteso) * 1e-12,
                        msg="%s: float backend %r != Unum %r"
                            % (nome, ottenuto, atteso))

    def test_tutti_i_nomi_sono_coperti(self):
        """Nobody may add a unit without adding it to FAMIGLIE above."""
        coperti = set()
        for _, nomi in FAMIGLIE:
            coperti.update(nomi)
        self.assertEqual(coperti, set(unita.__all__))


class TestCostantiNotoriamenteSbagliate(unittest.TestCase):
    """Regressions for constants that were wrong in the old code."""

    def test_megapascal_e_dieci_daN_su_cm2(self):
        # 1 MPa = 10 daN/cm² EXACTLY.  10.19716213 is kgf/cm²: daN and
        # kgf differ by 1.97% (1 daN = 10 N, 1 kgf = 9.80665 N).
        self.assertAlmostEqual(unita_float.MPa, 10.0, delta=1e-12)
        self.assertAlmostEqual(
            (1 * unita.MPa).asNumber(unita.daN / unita.cm2), 10.0, delta=1e-12)

    def test_daN_non_e_kgf(self):
        kgf = Unum.unit('kgf_test', 9.80665 * unita.N, 'kgf')
        self.assertAlmostEqual((1 * unita.daN).asNumber(kgf),
                               1.0 / 9.80665 * 10, delta=1e-12)
        self.assertNotAlmostEqual((1 * unita.daN).asNumber(kgf), 1.0, delta=0.01)

    def test_piede_e_0_3048_metri(self):
        # legacy/unita.py has FT = 0.3046*M -- a typo, off by 0.066%.
        self.assertAlmostEqual(unita_float.ft, 30.48, delta=1e-12)

    def test_ton_non_esiste_piu(self):
        # Dropped: ambiguous between 1000 daN and 1000 kgf (1.97% apart).
        self.assertNotIn('ton', unita.__all__)
        self.assertFalse(hasattr(unita, 'ton'))


class TestParitaTraBackend(unittest.TestCase):
    """The two modules must stay name-for-name interchangeable."""

    def test_stessi_nomi_esportati(self):
        self.assertEqual(unita.__all__, unita_float.__all__)

    def test_ogni_nome_esiste_davvero(self):
        for nome in unita.__all__:
            with self.subTest(unita=nome):
                self.assertTrue(hasattr(unita, nome))
                self.assertTrue(hasattr(unita_float, nome))

    def test_tolleranza_presente_in_entrambi_ma_non_esportata(self):
        self.assertTrue(hasattr(unita, 'TOL_LUNG'))
        self.assertTrue(hasattr(unita_float, 'TOL_LUNG'))
        self.assertNotIn('TOL_LUNG', unita.__all__)
        self.assertNotIn('TOL_LUNG', unita_float.__all__)

    def test_le_unita_base_valgono_uno(self):
        for nome in ['cm', 'daN', 's', 'rad']:
            with self.subTest(unita=nome):
                self.assertEqual(getattr(unita_float, nome), 1.0)

    def test_il_backend_float_non_e_tutto_uni(self):
        """Guards the single easiest misreading of unita_float."""
        self.assertNotEqual(unita_float.MPa, 1.0)
        self.assertNotEqual(unita_float.mm, 1.0)
        self.assertNotEqual(unita_float.kN, 1.0)


class TestDifferenziale(unittest.TestCase):
    """One formula, both backends, same answer.

    Catches a formula transcribed inconsistently.  It cannot catch a
    wrong conversion constant -- see TestFattoriDiConversione.
    """

    @staticmethod
    def modulo_elastico(rck, u):
        """NTC 2018 / EC2 Ecm, an empirical formula with a unit-bearing
        coefficient: normalise to the unit it was calibrated in, compute
        on a dimensionless ratio, re-attach the native unit."""
        fcm = rck + 8 * u.MPa
        return 22000 * (fcm / (10 * u.MPa)) ** 0.3 * u.MPa

    def test_stesso_risultato(self):
        con_unum = self.modulo_elastico(30 * unita.MPa, unita)
        con_float = self.modulo_elastico(30 * unita_float.MPa, unita_float)
        self.assertAlmostEqual(
            con_unum.asNumber(unita.daN / unita.cm2), con_float, delta=1e-9)

    def test_il_backend_unum_rileva_un_errore_dimensionale(self):
        """Adding a bare number to a stress must raise, not coerce."""
        with self.assertRaises(Unum.DimensionError):
            self.modulo_elastico(30 * unita.MPa, unita) + 5 * unita.cm


class TestValuta(unittest.TestCase):
    """The GUI edit-box evaluator."""

    def test_nomi_nudi_senza_prefisso(self):
        self.assertEqual(unita.valuta('14*mm'), 14 * unita.mm)

    def test_espressione_composta(self):
        self.assertEqual(unita.valuta('0.25*m + 3*cm'),
                         0.25 * unita.m + 3 * unita.cm)

    def test_lista(self):
        letto = unita.valuta('[12*mm, 14*mm, 16*mm]')
        self.assertEqual(len(letto), 3)
        self.assertEqual(letto[1], 14 * unita.mm)

    def test_refuso_solleva_nameerror(self):
        with self.assertRaises(NameError):
            unita.valuta('14*cmm')

    def test_maiuscole_sbagliate_sollevano(self):
        """The old all-caps spellings are no longer names."""
        with self.assertRaises(NameError):
            unita.valuta('14*MM')

    def test_builtins_non_raggiungibili(self):
        with self.assertRaises((NameError, TypeError)):
            unita.valuta('__import__("os").getcwd()')

    def test_tolleranza_non_digitabile(self):
        with self.assertRaises(NameError):
            unita.valuta('TOL_LUNG')

    def test_namespace_costruito_da_all(self):
        self.assertEqual(set(unita.NAMESPACE), set(unita.__all__))


class TestIdentificatoriLegali(unittest.TestCase):
    """Names must be typeable and must not shadow the language."""

    def test_nessun_nome_e_parola_chiave(self):
        import keyword
        for nome in unita.__all__:
            with self.subTest(unita=nome):
                self.assertFalse(keyword.iskeyword(nome))
                self.assertTrue(nome.isidentifier())

    def test_le_eccezioni_note(self):
        # `in` is a keyword and `min` a builtin, so these four spell out
        # while their SYMBOL stays conventional.
        self.assertEqual((1 * unita.inch).strUnit(), '[in]')
        self.assertEqual((1 * unita.minute).strUnit(), '[min]')
        self.assertEqual((1 * unita.hr).strUnit(), '[h]')
        self.assertEqual((1 * unita.day).strUnit(), '[d]')


if __name__ == '__main__':
    unittest.main()
