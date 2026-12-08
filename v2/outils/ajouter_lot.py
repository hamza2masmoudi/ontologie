"""Ajoute un lot (ontologie/lots/*.json) dans ontologie/ontologie.xlsx, puis lance l'import.

Contenu possible d'un lot :
  "supprimer"            : ids de nœuds à retirer (avec leurs relations)
  "noeuds"               : [id, famille, nom, description, source] ou {"id", "famille", "nom", "description", "source", "proprietes"}
  "relations"            : [source, relation, cible] ou [source, relation, cible, {propriétés}]
  "completer"            : {id: {propriété: valeur}} — remplit seulement les propriétés vides
  "relations_completer"  : [{"relation", "source"?, "cible"?, "proprietes"}] — idem pour les relations correspondantes

Règles : sauvegarde avant modification ; un nœud existant n'est jamais écrasé (même id + autre nom = conflit) ;
une valeur déjà saisie n'est jamais remplacée ; si l'import refuse le résultat, l'Excel d'origine est restauré.
Attention : le classeur est régénéré ; les colonnes ajoutées à la main (hors schéma) ne sont pas conservées.

Usage : .venv/bin/python outils/ajouter_lot.py ontologie/lots/<lot>.json [--essai]
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classeur import EXCEL, RACINE, charger_schema, construire_classeur, lire_classeur, sans_ou  # noqa: E402


def en_texte(v):
    return " ; ".join(v) if isinstance(v, list) else str(v)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lot = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    essai = "--essai" in sys.argv
    schema = charger_schema()
    cle_famille = {f["label"].lower(): f["cle"] for f in schema["familles"]} | {f["cle"]: f["cle"] for f in schema["familles"]}

    noeuds, relations, _ = lire_classeur(EXCEL, schema)
    noeuds, relations = sans_ou(noeuds), sans_ou(relations)
    print(f"Lot : {lot['lot']}")
    if lot.get("avertissement"):
        print(f"  ({lot['avertissement']})")

    # Suppressions
    retires = set(lot.get("supprimer", [])) & {n["id"] for n in noeuds}
    if retires:
        avant = len(relations)
        noeuds = [n for n in noeuds if n["id"] not in retires]
        relations = [r for r in relations if r["source"] not in retires and r["cible"] not in retires]
        print(f"  − {len(retires)} nœud(s) retiré(s) ({', '.join(sorted(retires))}) et {avant - len(relations)} relation(s)")

    # Nœuds
    par_id = {n["id"]: n for n in noeuds}
    ajoutes, presents, conflits = 0, 0, []
    for brut in lot.get("noeuds", []):
        if isinstance(brut, list):
            brut = dict(zip(["id", "famille", "nom", "description", "source"], brut))
        n = {"id": brut["id"], "famille": cle_famille[brut["famille"].lower()], "nom": brut["nom"],
             "description": brut.get("description", ""), "source": brut.get("source", ""),
             "proprietes": {k: en_texte(v) for k, v in brut.get("proprietes", {}).items() if v}}
        if n["id"] in par_id:
            if par_id[n["id"]]["nom"] == n["nom"]:
                presents += 1
                for k, v in n["proprietes"].items():
                    par_id[n["id"]]["proprietes"].setdefault(k, v)
            else:
                conflits.append(f"{n['id']} existe déjà sous le nom « {par_id[n['id']]['nom']} » (lot : « {n['nom']} »)")
            continue
        noeuds.append(n)
        par_id[n["id"]] = n
        ajoutes += 1
    if conflits:
        for c in conflits:
            print(f"  ✕ conflit : {c}")
        sys.exit("Lot non appliqué : renomme les id en conflit dans le lot ou dans l'Excel.")

    # Relations
    index = {(r["source"], r["relation"], r["cible"]): r for r in relations}
    rel_ajoutees = 0
    for brut in lot.get("relations", []):
        s, rel, c = brut[:3]
        props = {k: en_texte(v) for k, v in (brut[3] if len(brut) > 3 else {}).items() if v}
        if (s, rel, c) in index:
            for k, v in props.items():
                index[(s, rel, c)]["proprietes"].setdefault(k, v)
            continue
        r = {"source": s, "relation": rel, "cible": c, "proprietes": props}
        relations.append(r)
        index[(s, rel, c)] = r
        rel_ajoutees += 1

    # Compléments de propriétés (sans jamais écraser)
    completees, inconnus = 0, []
    for id_, props in lot.get("completer", {}).items():
        if id_ not in par_id:
            inconnus.append(id_); continue
        for k, v in props.items():
            if v and not par_id[id_]["proprietes"].get(k):
                par_id[id_]["proprietes"][k] = en_texte(v)
                completees += 1
    for regle in lot.get("relations_completer", []):
        for r in relations:
            if r["relation"] != regle["relation"]:
                continue
            if regle.get("source") and r["source"] != regle["source"]:
                continue
            if regle.get("cible") and r["cible"] != regle["cible"]:
                continue
            for k, v in regle["proprietes"].items():
                if v and not r["proprietes"].get(k):
                    r["proprietes"][k] = en_texte(v)
                    completees += 1
    if inconnus:
        print(f"  ⚠ compléments ignorés (nœuds absents) : {', '.join(inconnus)}")

    print(f"  + {ajoutes} nœud(s), {presents} déjà présent(s) · + {rel_ajoutees} relation(s) · {completees} propriété(s) renseignée(s)")
    if essai:
        print("Mode essai : rien n'a été enregistré.")
        return

    sauvegarde = RACINE / "ontologie" / "sauvegardes" / f"ontologie-{datetime.now():%Y%m%d-%H%M%S-%f}.xlsx"
    sauvegarde.parent.mkdir(exist_ok=True)
    shutil.copy2(EXCEL, sauvegarde)
    construire_classeur(schema, noeuds, relations).save(EXCEL)
    print(f"Excel mis à jour (sauvegarde : {sauvegarde.relative_to(RACINE)})\n")
    res = subprocess.run([sys.executable, str(RACINE / "outils" / "importer.py")])
    if res.returncode != 0:
        shutil.copy2(sauvegarde, EXCEL)
        sys.exit("Import refusé : l'Excel d'origine a été restauré.")


if __name__ == "__main__":
    main()
