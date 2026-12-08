"""Convertit ontologie/ontologie.xlsx du format v1 (onglets Noeuds + Relations) au format v2
(un onglet par famille, colonnes de propriétés). Sauvegarde l'ancien fichier avant.

Usage : .venv/bin/python outils/migrer_v2.py
"""
import shutil
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classeur import EXCEL, RACINE, charger_schema, construire_classeur, texte  # noqa: E402


def main():
    wb = load_workbook(EXCEL, read_only=True, data_only=True)
    if "Noeuds" not in wb.sheetnames:
        sys.exit("Le fichier est déjà au format v2 : rien à faire.")
    schema = charger_schema()
    par_label = {f["label"].lower(): f["cle"] for f in schema["familles"]}

    noeuds = []
    for ligne in wb["Noeuds"].iter_rows(min_row=2, max_col=5, values_only=True):
        id_, famille, nom, description, source = (texte(v) for v in ligne)
        if id_:
            noeuds.append({"id": id_, "famille": par_label[famille.lower()], "nom": nom,
                           "description": description, "source": source, "proprietes": {}})
    relations = []
    for ligne in wb["Relations"].iter_rows(min_row=2, max_col=3, values_only=True):
        s, r, c = (texte(v) for v in ligne)
        if s or r or c:
            relations.append({"source": s, "relation": r, "cible": c, "proprietes": {}})

    sauvegarde = RACINE / "ontologie" / "sauvegardes" / f"ontologie-v1-{datetime.now():%Y%m%d-%H%M%S}.xlsx"
    sauvegarde.parent.mkdir(exist_ok=True)
    shutil.copy2(EXCEL, sauvegarde)
    construire_classeur(schema, noeuds, relations).save(EXCEL)
    print(f"Migration v1 → v2 : {len(noeuds)} nœuds, {len(relations)} relations (sauvegarde : {sauvegarde.relative_to(RACINE)})")


if __name__ == "__main__":
    main()
