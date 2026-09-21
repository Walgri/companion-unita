# -*- coding: utf-8 -*-
"""Tests for presenta: the conversion-and-label step.

Run from the repo root:  python -m unittest discover -s tests

**COPIA DIVERGENTE**, per un test solo.  Viene da
companionpilastri_isolato/tests/test_presenta.py, dove l'ultimo test
fissa un buco noto: un rapporto adimensionale chiesto in gradi torna
scalato di 180/pi, in silenzio.  Qui quel buco e' chiuso sul backend
che controlla, quindi il test e' rovesciato.  E' marcato `FORK:`.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unita
import unita_float
from presenta import SIMBOLI, mostra, numero
from unum import Unum


BACKEND = (unita_float, unita)


def _simboloDiUnum(nome):
    """The symbol Unum itself prints for a unit, without the brackets.

    strUnit() wraps it in UNIT_FORMAT, "[%s]".  This is the authority
    the SIMBOLI table has to agree with.
    """
    return getattr(unita, nome).strUnit().strip('[]')


class TestTabellaSimboli(unittest.TestCase):
    """SIMBOLI must mirror unita.py, not a memory of it."""

    def test_copre_ogni_unita_col_simbolo_diverso_dal_nome(self):
        """The whole point of the table: no unit may print its own name
        when its symbol is something else.  Seven do today; if someone
        adds an eighth to unita.py this fails until it is listed."""
        mancanti = [n for n in unita.__all__
                    if _simboloDiUnum(n) != n and n not in SIMBOLI]
        self.assertEqual(mancanti, [])

    def test_i_simboli_sono_quelli_di_unum(self):
        for nome, simbolo in SIMBOLI.items():
            with self.subTest(unita=nome):
                self.assertEqual(simbolo, _simboloDiUnum(nome))

    def test_non_contiene_voci_superflue(self):
        """A unit whose symbol IS its name must not be in the table:
        it would be dead weight and the next reader would trust it."""
        superflue = [n for n in SIMBOLI if _simboloDiUnum(n) == n]
        self.assertEqual(superflue, [])

    def test_non_contiene_nomi_inesistenti(self):
        for nome in SIMBOLI:
            with self.subTest(unita=nome):
                self.assertIn(nome, unita.__all__)
                self.assertTrue(hasattr(unita_float, nome))

    def test_le_sette_di_oggi(self):
        """Pinned, so that a change to the set is deliberate."""
        self.assertEqual(sorted(SIMBOLI),
                         ['arcmin', 'arcsec', 'day', 'deg', 'hr',
                          'inch', 'minute'])


class TestEtichetta(unittest.TestCase):
    """The defect this module was written for."""

    def test_i_gradi_non_si_scrivono_deg(self):
        for u in BACKEND:
            with self.subTest(backend=u.__name__):
                self.assertEqual(mostra(11 * u.deg, 'deg', u), "11.00 °")

    def test_le_sette_stampano_il_simbolo(self):
        atteso = {'deg': '°', 'arcmin': "'", 'arcsec': "''",
                  'minute': 'min', 'hr': 'h', 'day': 'd', 'inch': 'in'}
        for u in BACKEND:
            for nome, simbolo in atteso.items():
                with self.subTest(backend=u.__name__, unita=nome):
                    testo = mostra(3 * getattr(u, nome), nome, u)
                    self.assertEqual(testo, "3.00 " + simbolo)

    def test_le_altre_stampano_il_proprio_nome(self):
        for u in BACKEND:
            for nome in unita.__all__:
                if nome in SIMBOLI:
                    continue
                with self.subTest(backend=u.__name__, unita=nome):
                    testo = mostra(3 * getattr(u, nome), nome, u)
                    self.assertEqual(testo, "3.00 " + nome)

    def test_aree_e_volumi_restano_ascii(self):
        """User's decision: no superscripts in text output."""
        for nome in ['m2', 'cm2', 'mm2', 'm3', 'cm3', 'mm3']:
            with self.subTest(unita=nome):
                testo = mostra(getattr(unita_float, nome), nome)
                self.assertEqual(testo, "1.00 " + nome)
                self.assertNotIn('²', testo)
                self.assertNotIn('³', testo)


class TestConversione(unittest.TestCase):
    """The part that already worked, pinned so the patch cannot move it."""

    def test_il_momento_torna_in_kNm(self):
        self.assertEqual(mostra(1453000.0, 'kNm', unita_float), "145.30 kNm")
        self.assertEqual(mostra(145.3 * unita.kNm, 'kNm', unita),
                         "145.30 kNm")

    def test_converte_da_qualunque_unita_di_partenza(self):
        """Unum holds the value in whatever unit the formula left it in;
        the column must come out in the unit the document wants."""
        m = (145.3 * unita.kNm).asUnit(unita.daNcm)
        self.assertEqual(mostra(m, 'kNm', unita), "145.30 kNm")

    def test_stesso_testo_sui_due_backend(self):
        for nome in unita.__all__:
            with self.subTest(unita=nome):
                self.assertEqual(
                    mostra(7 * getattr(unita_float, nome), nome, unita_float),
                    mostra(7 * getattr(unita, nome), nome, unita))

    def test_stesso_numero_sui_due_backend(self):
        for nome in unita.__all__:
            with self.subTest(unita=nome):
                self.assertAlmostEqual(
                    numero(7 * getattr(unita_float, nome), nome, unita_float),
                    numero(7 * getattr(unita, nome), nome, unita),
                    delta=1e-9)

    def test_decimali(self):
        v = 1453000.0
        self.assertEqual(mostra(v, 'kNm', unita_float, 0), "145 kNm")
        self.assertEqual(mostra(v, 'kNm', unita_float, 4), "145.3000 kNm")


class TestAdimensionale(unittest.TestCase):

    def test_senza_um_non_c_e_etichetta(self):
        self.assertEqual(mostra(0.847), "0.85")
        self.assertEqual(mostra(0.847, None, unita), "0.85")

    def test_senza_um_su_un_unum_adimensionale(self):
        sfrutt = (30 * unita.kN) / (100 * unita.kN)
        self.assertEqual(mostra(sfrutt, None, unita), "0.30")

    def test_numero_senza_um(self):
        self.assertEqual(numero(0.847), 0.847)


class TestErrori(unittest.TestCase):

    def test_unita_inesistente_solleva(self):
        for u in BACKEND:
            with self.subTest(backend=u.__name__):
                with self.assertRaises(AttributeError):
                    mostra(1.0, 'kNm3', u)

    def test_un_simbolo_non_e_una_chiave(self):
        """The whole reason the two jobs had to be split: the symbol
        cannot be used to look the unit up."""
        with self.assertRaises(AttributeError):
            mostra(1.0, '°', unita)

    def test_dimensione_sbagliata_solleva_con_unum(self):
        with self.assertRaises(Unum.DimensionError):
            mostra(145.3 * unita.kNm, 'MPa', unita)

    def test_la_famiglia_adimensionale_ora_e_protetta(self):
        """FORK: il rovescio del test che sta nella copia di origine.

        La', un rapporto di sfruttamento chiesto in gradi tornava
        scalato di 180/pi senza un lamento, su tutti e due i backend, e
        il test lo fissava come buco noto.  Qui `rad` e' un'unita' di
        base e il backend che controlla rifiuta la domanda.

        Il backend float resta scoperto, e **deve** restarlo: un float
        non sa di essere un rapporto, e renderlo capace di saperlo
        vorrebbe dire rifare Unum in un modulo che esiste per non
        esserlo.  E' il motivo per cui i test girano anche con `unita`.
        """
        with self.assertRaises(Unum.DimensionError):
            numero(0.30, 'deg', unita)
        self.assertAlmostEqual(numero(0.30, 'deg', unita_float),
                               17.188733853924695, delta=1e-9)


if __name__ == '__main__':
    unittest.main()
