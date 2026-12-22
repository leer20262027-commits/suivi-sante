# -*- coding: utf-8 -*-
"""
Couche d'acces aux donnees.

Le test central est celui des valeurs DECIMAL : PyMySQL les rend sous
forme de decimal.Decimal, que SQLite ne produit jamais. Sans conversion,
les pages de statistiques tombaient en TypeError sur MySQL alors que
tout passait en local. Ce test fige la correction.
"""
import decimal
import json

from suivisante import bd


def test_decimal_entier_devient_entier():
    assert bd._normaliser(decimal.Decimal("42")) == 42
    assert isinstance(bd._normaliser(decimal.Decimal("42")), int)


def test_decimal_fractionnaire_devient_flottant():
    valeur = bd._normaliser(decimal.Decimal("39.5"))
    assert isinstance(valeur, float)
    assert abs(valeur - 39.5) < 1e-9


def test_valeur_normalisee_supporte_les_calculs_en_flottant():
    """C'est exactement l'operation qui levait TypeError."""
    nb_positifs = bd._normaliser(decimal.Decimal("61"))
    assert round(100.0 * nb_positifs / 212, 1) == 28.8


def test_valeur_normalisee_est_serialisable_en_json():
    """Les graphiques passent par tojson : un Decimal ferait echouer."""
    serie = [bd._normaliser(decimal.Decimal(n)) for n in ("12", "0", "7.5")]
    assert json.loads(json.dumps(serie)) == [12, 0, 7.5]


def test_les_autres_types_passent_sans_modification():
    for valeur in ("texte", 3, None, True, 1.5):
        assert bd._normaliser(valeur) is valeur or bd._normaliser(valeur) == valeur
