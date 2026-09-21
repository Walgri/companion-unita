# -*- coding: utf-8 -*-
"""I wrapper trigonometrici: `import trig` al posto di `import math`.

Due cose vanno provate, e sono diverse fra loro.

La prima è che le sette funzioni angolari **pretendono** un angolo e
lo **restituiscono**, così `h = r * sin(30*DEG)` si scrive come sul
foglio di carta e `sin(0.5)` protesta.

La seconda è che **non si perde niente di `math`**.  È la condizione
perché la sostituzione sia accettabile: un modulo che copre metà della
libreria standard non si può importare al posto suo, e chi ci provasse
tornerebbe a `import math` alla prima `sqrt` mancante -- scavalcando la
protezione senza accorgersene.
"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import trig
import unita
from unum import Unum

DEG, RAD = unita.deg, unita.rad
CM, KN = unita.cm, unita.kN


class TestNonSiPerdeNientteDiMath(unittest.TestCase):
    """La condizione perché `import trig` sostituisca `import math`."""

    def test_ogni_nome_pubblico_di_math_e_presente(self):
        mancanti = [n for n in dir(math)
                    if not n.startswith('_') and not hasattr(trig, n)]
        self.assertEqual(mancanti, [])

    def test_e_non_sono_quattro_gatti(self):
        """Se un domani `math` si svuotasse, il test sopra passerebbe
        lo stesso.  Questo dice che stiamo davvero coprendo la
        libreria."""
        pubblici = [n for n in dir(math) if not n.startswith('_')]
        self.assertGreater(len(pubblici), 50)

    def test_le_costanti_e_le_funzioni_non_angolari_sono_quelle(self):
        self.assertIs(trig.pi, math.pi)
        self.assertIs(trig.sqrt, math.sqrt)
        self.assertIs(trig.log, math.log)
        self.assertIs(trig.floor, math.floor)
        self.assertAlmostEqual(trig.sqrt(2), math.sqrt(2), delta=1e-15)

    def test_le_iperboliche_non_sono_avvolte(self):
        """Il loro argomento è un numero puro, non un angolo.

        Avvolgerle sarebbe un errore concettuale, e con `rad` unità di
        base `sinh(0.5*RAD)` solleva -- che è la risposta giusta.
        """
        for nome in ('sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh'):
            with self.subTest(funzione=nome):
                self.assertIs(getattr(trig, nome), getattr(math, nome))
        self.assertAlmostEqual(trig.sinh(0.5), math.sinh(0.5), delta=1e-15)
        with self.assertRaises(Unum.DimensionError):
            trig.sinh(0.5 * RAD)


class TestLeDirettePretendonoUnAngolo(unittest.TestCase):

    def test_come_sul_foglio_di_carta(self):
        self.assertAlmostEqual(trig.sin(30 * DEG), 0.5, delta=1e-15)
        self.assertAlmostEqual(trig.cos(60 * DEG), 0.5, delta=1e-15)
        self.assertAlmostEqual(trig.tan(45 * DEG), 1.0, delta=1e-12)

    def test_h_uguale_r_per_sin(self):
        """L'idioma che ha motivato il modulo."""
        h = 2 * unita.m * trig.sin(30 * DEG)
        self.assertAlmostEqual(h.asNumber(unita.m), 1.0, delta=1e-15)

    def test_i_radianti_vanno_bene_come_i_gradi(self):
        self.assertAlmostEqual(trig.sin(math.pi / 6 * RAD), 0.5,
                               delta=1e-15)
        self.assertAlmostEqual(trig.sin(30 * DEG),
                               trig.sin(math.pi / 6 * RAD), delta=1e-15)

    def test_un_numero_nudo_protesta(self):
        for f in (trig.sin, trig.cos, trig.tan):
            with self.subTest(funzione=f.__name__):
                with self.assertRaises(TypeError):
                    f(0.5)

    def test_e_lo_dice_come_si_scrive(self):
        """Il messaggio è metà del valore: dice cosa fare, non solo
        che è andata male."""
        with self.assertRaises(TypeError) as ctx:
            trig.sin(30)
        testo = str(ctx.exception)
        self.assertIn('30', testo)
        self.assertIn('30*DEG', testo)

    def test_un_unum_che_angolo_non_e_protesta_anche_lui(self):
        with self.assertRaises(Unum.DimensionError):
            trig.sin(2 * CM)


class TestLeInverseRestituisconoUnAngolo(unittest.TestCase):
    """Così il valore nasce già protetto, invece di nascere nudo."""

    def test_portano_l_unita(self):
        for f, v in ((trig.asin, 0.5), (trig.acos, 0.5), (trig.atan, 1.0)):
            with self.subTest(funzione=f.__name__):
                self.assertEqual(f(v).strUnit(), '[rad]')

    def test_i_valori_sono_giusti(self):
        self.assertAlmostEqual(trig.asin(0.5).asNumber(DEG), 30.0,
                               delta=1e-12)
        self.assertAlmostEqual(trig.acos(0.5).asNumber(DEG), 60.0,
                               delta=1e-12)
        self.assertAlmostEqual(trig.atan(1.0).asNumber(DEG), 45.0,
                               delta=1e-12)

    def test_andata_e_ritorno(self):
        self.assertAlmostEqual(trig.sin(trig.asin(0.3)), 0.3, delta=1e-15)

    def test_atan2_con_unita_omogenee(self):
        self.assertAlmostEqual(trig.atan2(1 * CM, 1 * CM).asNumber(DEG),
                               45.0, delta=1e-12)
        self.assertAlmostEqual(trig.atan2(1 * unita.m, 100 * CM)
                               .asNumber(DEG), 45.0, delta=1e-12)

    def test_atan2_su_numeri_nudi(self):
        """È il rapporto a contare, quindi due numeri vanno bene."""
        self.assertAlmostEqual(trig.atan2(1.0, 1.0).asNumber(DEG), 45.0,
                               delta=1e-12)

    def test_atan2_con_unita_disomogenee_solleva(self):
        with self.assertRaises(Unum.DimensionError):
            trig.atan2(1 * CM, 1 * KN)


class TestLaPortaDiServizio(unittest.TestCase):
    """`radians` e `degrees` restano quelle di `math`.

    Sono documentate come porta di servizio: innocue, ma esistono.
    Il test c'è perché la cosa sia dichiarata e non scoperta.
    """

    def test_sono_quelle_di_math(self):
        self.assertIs(trig.radians, math.radians)
        self.assertIs(trig.degrees, math.degrees)

    def test_producono_numeri_nudi_che_sin_rifiuta(self):
        nudo = trig.radians(30)
        self.assertAlmostEqual(nudo, 0.5235987755982988, delta=1e-15)
        with self.assertRaises(TypeError):
            trig.sin(nudo)

    def test_il_limite_vero_del_modulo(self):
        """`import math` distratta scavalca tutto senza dire niente.

        La protezione che non si disattiva per distrazione è `rad`
        unità di base in unum.py, perché viaggia con i valori e non con
        gli import.  Questo modulo è comodità; quello è il paracadute.
        """
        self.assertAlmostEqual(math.sin(math.radians(30)), 0.5,
                               delta=1e-15)
        with self.assertRaises(TypeError):
            trig.sin(math.radians(30))


if __name__ == '__main__':
    unittest.main()
