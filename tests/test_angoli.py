# -*- coding: utf-8 -*-
"""La patch: il radiante come unità di base (local change 4).

**Ogni caso è asserito due volte**: come si comporta upstream, dove
`rad` è definito `m/m`, e come si comporta questo fork.  Il test non
documenta solo il nuovo comportamento, documenta il **guadagno** -- e
se un domani qualcuno riportasse `rad` a `m/m`, metà di questi test lo
direbbe subito.

La semantica upstream è ricreata **nello stesso processo**, definendo
`radSI`/`degSI` con la definizione di upstream accanto al `rad` del
fork.  Non serve né un file temporaneo né un sottoprocesso: la
differenza sta tutta nel `conv` passato a `Unum.unit`, e due unità con
`conv` diversi convivono benissimo nella stessa tabella.
"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unita
from unum import Unum, m

DEG, RAD = unita.deg, unita.rad
M, CM = unita.m, unita.cm

# -- la semantica di upstream, ricreata qui accanto --------------------
# `rad = _unit('rad', m / m, 'radian')` è la riga esatta di unum 04.00.
RAD_SI = Unum.unit('radSI', m / m, 'radiante, definito come upstream')
DEG_SI = Unum.unit('degSI', math.pi / 180 * RAD_SI, 'grado, come upstream')


class TestIlRadianteEUnitaDiBase(unittest.TestCase):
    """Il cuore della patch, in quattro righe."""

    def test_rad_porta_il_proprio_simbolo(self):
        self.assertEqual((1 * RAD).strUnit(), '[rad]')

    def test_rad_non_ha_niente_in_cui_normalizzarsi(self):
        """Upstream `rad` si normalizza in [], qui resta [rad]."""
        self.assertEqual((2 * RAD).copy(normalized=True).strUnit(), '[rad]')
        self.assertEqual((2 * RAD_SI).copy(normalized=True).strUnit(), '[]')

    def test_i_gradi_si_convertono_in_radianti(self):
        self.assertAlmostEqual((180 * DEG).asNumber(RAD), math.pi,
                               delta=1e-12)

    def test_un_angolo_non_e_un_numero(self):
        with self.assertRaises(Unum.DimensionError):
            float(1 * RAD)
        self.assertAlmostEqual(float(1 * RAD_SI), 1.0, delta=1e-12)


class TestIncidente(unittest.TestCase):
    """Il caso vero: una formula empirica dichiarata in gradi.

    Quattro modi di consumare un angolo.  Sotto upstream tre su quattro
    passano in silenzio restituendo radianti; qui sollevano.
    """

    def setUp(self):
        self.phi = 11.0 * DEG
        self.phiSI = 11.0 * DEG_SI

    def test_la_divisione_da_sola_non_protegge(self):
        """Contro l'intuizione: il simbolo sopravvive in **entrambe**.

        È il motivo per cui l'errore è sfuggito.  Dividere un angolo
        per un numero lascia un angolo, e guardando quel risultato si
        conclude che va tutto bene.  Il guasto arriva al passo dopo.
        """
        self.assertEqual((self.phi / 2).strUnit(), '[°]')
        self.assertEqual((self.phiSI / 2).strUnit(), '[degSI]')

    def test_somma_con_un_numero_nudo(self):
        with self.assertRaises(Unum.DimensionError):
            self.phi / 2 + 1.0
        # upstream: nessun errore, e il numero è in RADIANTI
        self.assertAlmostEqual(float(self.phiSI / 2 + 1.0),
                               math.radians(5.5) + 1.0, delta=1e-12)

    def test_confronto_con_un_numero_nudo(self):
        with self.assertRaises(Unum.DimensionError):
            self.phi / 2 == 5.5
        # upstream: risponde, e risponde di no
        self.assertFalse(self.phiSI / 2 == 5.5)

    def test_float_di_un_angolo(self):
        with self.assertRaises(Unum.DimensionError):
            float(self.phi / 2)
        self.assertAlmostEqual(float(self.phiSI / 2), math.radians(5.5),
                               delta=1e-12)

    def test_la_formula_scritta_bene_funziona_in_entrambe(self):
        """`asNumber(DEG)` è la scrittura giusta, e non cambia."""
        self.assertAlmostEqual(self.phi.asNumber(DEG) / 30.0,
                               11.0 / 30.0, delta=1e-12)
        self.assertAlmostEqual(self.phiSI.asNumber(DEG_SI) / 30.0,
                               11.0 / 30.0, delta=1e-12)

    def test_la_formula_scritta_male(self):
        """L'incidente esatto: `angolo / 30` invece di
        `angolo.asNumber(DEG) / 30`.

        Upstream restituisce un numero plausibile, sbagliato di 180/pi.
        Qui si ferma prima di produrlo.
        """
        sbagliato = float(self.phiSI / 30.0)
        self.assertAlmostEqual(sbagliato, math.radians(11.0) / 30.0,
                               delta=1e-15)
        self.assertAlmostEqual(sbagliato * (180.0 / math.pi),
                               11.0 / 30.0, delta=1e-12)
        with self.assertRaises(Unum.DimensionError):
            float(self.phi / 30.0)


class TestIlPrezzo(unittest.TestCase):
    """Cosa costa la patch, per intero: `m/m` non è più un angolo.

    Un angolo legittimamente nato da un rapporto -- arco su raggio --
    va promosso a mano.  È l'unico conto da pagare, e questi test lo
    descrivono perché chi lo paga sappia quanto è.

    `raggio * angolo` sembrava un altro costo e non lo è: vedi
    `TestArcoUgualeRaggioPerAngolo`.
    """

    def test_un_angolo_nato_da_un_rapporto_non_e_un_angolo(self):
        arco, raggio = 1.5 * M, 3.0 * M
        with self.assertRaises(Unum.DimensionError):
            (arco / raggio).asNumber(DEG)
        # upstream lo accettava senza fiatare
        self.assertAlmostEqual((1.5 * M / (3.0 * M)).asNumber(DEG_SI),
                               math.degrees(0.5), delta=1e-9)

    def test_si_promuove_esplicitamente_con_RAD(self):
        arco, raggio = 1.5 * M, 3.0 * M
        angolo = (arco / raggio) * RAD
        self.assertAlmostEqual(angolo.asNumber(DEG), math.degrees(0.5),
                               delta=1e-9)


class TestArcoUgualeRaggioPerAngolo(unittest.TestCase):
    """`l = r * θ` vale **se e solo se** θ è in radianti.

    È una precondizione che nella notazione non si vede.  Upstream te la
    soddisfa in silenzio -- e così facendo rende le due scritture
    indistinguibili, `[m]` tutte e due.  Qui la devi dichiarare, e la
    scrittura che non la dichiara non è una lunghezza.

    Non è il prezzo della patch: è un guadagno.  `[m.°]` non è un'unità
    assurda per sbaglio, è la diagnosi -- dice "hai moltiplicato metri
    per gradi", che non è un arco.  Che il numero diventi giusto dopo la
    conversione è una proprietà della conversione, non della formula.
    """

    def setUp(self):
        self.raggio = 3.0 * M

    def test_upstream_forma_la_stessa_scrittura_muta(self):
        """La differenza non è nell'espressione: è che upstream la
        **dissolve**.

        Anche là `raggio * (30*DEG)` è un `[m.deg]`, identico a quello
        di qui.  Solo che alla prima occasione -- visualizzazione,
        somma, confronto -- sparisce, e quello che resta è una
        lunghezza in cui la conversione non si vede più.
        """
        gradi = self.raggio * (30 * DEG_SI)
        self.assertEqual(gradi.strUnit(), '[degSI.m]')
        self.assertEqual(gradi.copy(normalized=True).strUnit(), '[m]')

    def test_upstream_non_distingue_le_due_scritture(self):
        """Il punto.  Stesso tipo, due lunghezze plausibili, 57x."""
        gradi = (self.raggio * (30 * DEG_SI)).copy(normalized=True)
        radianti = (self.raggio * (30 * RAD_SI)).copy(normalized=True)
        self.assertEqual(gradi.strUnit(), '[m]')
        self.assertEqual(radianti.strUnit(), '[m]')
        self.assertAlmostEqual(gradi.asNumber(M), 3.0 * math.pi / 6,
                               delta=1e-12)
        self.assertAlmostEqual(radianti.asNumber(M), 90.0, delta=1e-12)

    def test_qui_la_scrittura_muta_non_si_dissolve(self):
        """Qui `[m.°]` resta `[m.°]` anche normalizzando: non c'è
        niente in cui il grado possa sciogliersi."""
        muta = self.raggio * (30 * DEG)
        self.assertEqual(muta.strUnit(), '[m.°]')
        self.assertEqual(muta.copy(normalized=True).strUnit(), '[m.°]')
        with self.assertRaises(Unum.DimensionError):
            muta.asNumber(M)

    def test_e_quella_giusta_dichiara_i_radianti(self):
        arco = self.raggio * (30 * DEG).asNumber(RAD)
        self.assertAlmostEqual(arco.asNumber(M), 3.0 * math.pi / 6,
                               delta=1e-12)

    def test_vale_anche_partendo_dai_radianti(self):
        """Nessuna scorciatoia: anche chi ha già i radianti lo dichiara."""
        with self.assertRaises(Unum.DimensionError):
            (self.raggio * (math.pi / 6 * RAD)).asNumber(M)
        arco = self.raggio * (math.pi / 6 * RAD).asNumber(RAD)
        self.assertAlmostEqual(arco.asNumber(M), 3.0 * math.pi / 6,
                               delta=1e-12)


class TestIRapportiCheAngoliNonSono(unittest.TestCase):
    """Freccia/luce, il caso più frequente nel lavoro vero.

    Un rapporto di inflessione si confronta con 1/250, 1/300, 1/500.
    Non è un angolo e non lo è mai stato -- un angolo sarebbe
    arco/raggio, che è un'altra cosa.
    """

    def setUp(self):
        self.rapporto = (2.4 * CM) / (600.0 * CM)

    def test_resta_un_rapporto_puro(self):
        self.rapporto.checkNoUnit()
        self.assertAlmostEqual(float(self.rapporto), 1 / 250.0, delta=1e-15)

    def test_si_confronta_col_limite(self):
        self.assertTrue(self.rapporto <= 1 / 250.0)
        self.assertFalse(self.rapporto < 1 / 300.0)

    def test_chiederlo_in_gradi_ora_solleva(self):
        """La protezione guadagnata, nel caso che capita davvero.

        Upstream rispondeva con un numero plausibile a una domanda
        priva di senso.
        """
        with self.assertRaises(Unum.DimensionError):
            self.rapporto.asNumber(DEG)
        uguale = (2.4 * CM) / (600.0 * CM)
        self.assertAlmostEqual(uguale.asNumber(DEG_SI),
                               math.degrees(1 / 250.0), delta=1e-12)


class TestCheCosaContinuaAFunzionare(unittest.TestCase):
    """La patch non deve aver rotto l'uso normale degli angoli."""

    def test_conversioni_fra_unita_di_angolo(self):
        self.assertAlmostEqual((90 * DEG).asNumber(RAD), math.pi / 2,
                               delta=1e-12)
        self.assertAlmostEqual((1 * unita.giro).asNumber(DEG), 360.0,
                               delta=1e-9)
        self.assertAlmostEqual((1 * DEG).asNumber(unita.arcmin), 60.0,
                               delta=1e-9)
        self.assertAlmostEqual((1 * unita.arcmin).asNumber(unita.arcsec),
                               60.0, delta=1e-9)

    def test_asUnit_conserva_l_unita(self):
        self.assertEqual((math.pi * RAD).asUnit(DEG).strUnit(), '[°]')

    def test_somma_e_confronto_fra_angoli(self):
        self.assertAlmostEqual((30 * DEG + 60 * DEG).asNumber(DEG), 90.0,
                               delta=1e-9)
        self.assertTrue(90 * DEG > math.pi / 4 * RAD)
        self.assertAlmostEqual((180 * DEG - math.pi * RAD).asNumber(DEG),
                               0.0, delta=1e-9)

    def test_angolo_per_numero(self):
        self.assertAlmostEqual((2 * (30 * DEG)).asNumber(DEG), 60.0,
                               delta=1e-9)

    def test_confronto_con_lo_zero_nudo(self):
        """Local change 1: vale anche per gli angoli."""
        self.assertTrue(30 * DEG > 0)
        self.assertFalse(-30 * DEG > 0)

    def test_si_stampa(self):
        self.assertEqual(str(11 * DEG).strip(), '11.00 [°]')
        self.assertEqual(format(11 * DEG, '.3f'), '11.000 [°]')


if __name__ == '__main__':
    unittest.main()
