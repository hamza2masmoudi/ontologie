"""Importe ontologie/ontologie.xlsx (format v2), vérifie sa cohérence et met à jour la maquette.

Erreurs (import refusé) : id manquant ou en double, nom manquant, nœud inexistant,
relation inconnue ou entre les mauvaises familles, valeur de propriété hors liste.
Avertissements (import accepté) : préfixe d'id incohérent, description vide, nœud sans relation,
relation en double, propriétaire inconnu, colonnes ignorées.

Usage : .venv/bin/python outils/importer.py [chemin.xlsx]
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classeur import EXCEL, RACINE, charger_schema, lire_classeur, valeurs_multiples  # noqa: E402

SORTIE_JSON = RACINE / "ontologie" / "ontologie.json"
SORTIE_JS = RACINE / "maquette" / "ontologie.js"


def verifier_proprietes(props, definitions, ou, erreurs):
    """Contrôle les valeurs et renvoie les propriétés typées (liste pour les valeurs multiples)."""
    par_cle = {p["cle"]: p for p in definitions}
    sortie = {}
    for cle, brut in props.items():
        p = par_cle[cle]
        valeurs = valeurs_multiples(brut) if p.get("multiple") else [brut]
        if p.get("valeurs"):
            hors = [v for v in valeurs if v not in p["valeurs"]]
            if hors:
                erreurs.append(f"{ou} : « {p['label']} » = {', '.join(hors)} hors liste (valeurs permises : {' · '.join(p['valeurs'])})")
                continue
        sortie[cle] = valeurs if p.get("multiple") else valeurs[0]
    return sortie


def main():
    schema = charger_schema()
    fichier = Path(sys.argv[1]) if len(sys.argv) > 1 else EXCEL
    noeuds_bruts, relations_brutes, problemes = lire_classeur(fichier, schema)
    erreurs = [m for t, m in problemes if t == "erreur"]
    avertissements = [m for t, m in problemes if t == "avertissement"]
    familles = {f["cle"]: f for f in schema["familles"]}
    regles = {r["nom"]: r for r in schema["relations"]}

    noeuds, vus = [], set()
    for n in noeuds_bruts:
        ou, f = n["ou"], familles[n["famille"]]
        if not n["id"]:
            erreurs.append(f"{ou} : id manquant"); continue
        if n["id"] in vus:
            erreurs.append(f"{ou} : id {n['id']} en double"); continue
        if not n["nom"]:
            erreurs.append(f"{ou} : nom manquant ({n['id']})"); continue
        if not n["id"].upper().startswith(f["prefixe"]):
            avertissements.append(f"{ou} : {n['id']} devrait commencer par {f['prefixe']}")
        if not n["description"]:
            avertissements.append(f"{ou} : description vide ({n['id']})")
        vus.add(n["id"])
        props = verifier_proprietes(n["proprietes"], f["proprietes"], ou, erreurs)
        noeuds.append({"id": n["id"], "famille": n["famille"], "nom": n["nom"], "description": n["description"],
                       "source": n["source"], "proprietes": props, "_ou": ou})

    famille_de = {n["id"]: n["famille"] for n in noeuds}
    for n in noeuds:  # propriétés qui pointent vers un autre nœud
        for p in familles[n["famille"]]["proprietes"]:
            ref = p.get("reference")
            v = n["proprietes"].get(p["cle"])
            if ref and v and famille_de.get(v) != ref:
                avertissements.append(f"{n['_ou']} : « {p['label']} » = {v} n'est pas un nœud {familles[ref]['label']}")

    relations, deja = [], set()
    for r in relations_brutes:
        ou, regle = r["ou"], regles.get(r["relation"])
        if not regle:
            erreurs.append(f"{ou} : relation « {r['relation']} » inconnue"); continue
        manquants = [x or "(vide)" for x in (r["source"], r["cible"]) if x not in famille_de]
        if manquants:
            erreurs.append(f"{ou} : nœud(s) inexistant(s) {', '.join(manquants)}"); continue
        fs, fc = famille_de[r["source"]], famille_de[r["cible"]]
        if (fs, fc) != (regle["de"], regle["vers"]):
            erreurs.append(f"{ou} : « {r['source']} {r['relation']} {r['cible']} » interdit — {r['relation']} va de "
                           f"{familles[regle['de']]['label']} vers {familles[regle['vers']]['label']} "
                           f"(ici {familles[fs]['label']} → {familles[fc]['label']})")
            continue
        cle = (r["source"], r["relation"], r["cible"])
        if cle in deja:
            avertissements.append(f"{ou} : relation en double {' '.join(cle)} (ignorée)"); continue
        deja.add(cle)
        props = verifier_proprietes(r["proprietes"], regle["proprietes"], ou, erreurs)
        if r["relation"] == "menace" and props.get("vraisemblance") and props.get("impact"):
            props["risque"] = int(props["vraisemblance"][0]) * int(props["impact"][0])
        relations.append({"source": r["source"], "relation": r["relation"], "cible": r["cible"], "proprietes": props})

    relies = {r["source"] for r in relations} | {r["cible"] for r in relations}
    for n in noeuds:
        if n["id"] not in relies:
            avertissements.append(f"Nœud sans relation : {n['id']} — {n['nom']}")

    compte = Counter(n["famille"] for n in noeuds)
    remplies = sum(len(n["proprietes"]) for n in noeuds)
    possibles = sum(len(familles[n["famille"]]["proprietes"]) for n in noeuds)
    print(f"Fichier : {fichier.name}")
    print("Nœuds : " + " · ".join(f"{familles[c]['label']} {compte.get(c, 0)}" for c in familles) + f"  (total {len(noeuds)})")
    print(f"Relations : {len(relations)} · " + " · ".join(f"{k} {v}" for k, v in Counter(r['relation'] for r in relations).items()))
    print(f"Propriétés renseignées : {remplies} sur {possibles} ({round(100 * remplies / max(possibles, 1))} %)")
    for a in avertissements[:40]:
        print(f"  ⚠ {a}")
    if len(avertissements) > 40:
        print(f"  … et {len(avertissements) - 40} autre(s) avertissement(s)")
    for e in erreurs[:60]:
        print(f"  ✕ {e}")
    if erreurs:
        sys.exit(f"\n{len(erreurs)} erreur(s) : import refusé, la maquette n'a pas été modifiée.")

    for n in noeuds:
        n.pop("_ou")
    donnees = {"schema": schema, "noeuds": noeuds, "relations": relations}
    contenu = json.dumps(donnees, ensure_ascii=False, indent=1)
    SORTIE_JSON.write_text(contenu, encoding="utf-8")
    SORTIE_JS.write_text("// Généré par outils/importer.py — ne pas modifier à la main.\nconst ONTOLOGIE = " + contenu + ";\n",
                         encoding="utf-8")
    print(f"\n✓ Import réussi ({len(avertissements)} avertissement(s)) → {SORTIE_JSON.relative_to(RACINE)} et {SORTIE_JS.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
