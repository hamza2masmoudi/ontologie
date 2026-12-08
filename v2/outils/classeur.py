"""Lecture et écriture du classeur de l'ontologie (format v2 : un onglet par famille + Relations).

Modèle de données commun aux outils :
  nœud     = {"id", "famille", "nom", "description", "source", "proprietes": {cle: texte}}
  relation = {"source", "relation", "cible", "proprietes": {cle: texte}}
Les propriétés à valeurs multiples sont écrites « valeur 1 ; valeur 2 » dans l'Excel.
"""
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

RACINE = Path(__file__).resolve().parent.parent
EXCEL = RACINE / "ontologie" / "ontologie.xlsx"
LIGNES_MAX = 2000
COLONNES_BASE = [("id", "id", 12), ("nom", "nom", 42), ("description", "description", 60), ("source", "source", 34)]
COULEUR_FAMILLE = {"socle": "046201", "evenement": "6A4F9B", "mesure": "307E2A",
                   "acteur": "5D9A54", "actif": "4F7F2E", "pilotage": "3E6B35"}
COULEURS_RELATIONS = ["046201", "307E2A", "6A4F9B", "5D9A54", "8168AA", "3E6B35", "4F7F2E", "9882B9", "2F5E2A"]
SEPARATEUR = ";"


def charger_schema():
    return json.loads((RACINE / "ontologie" / "schema.json").read_text(encoding="utf-8"))


def texte(v):
    return str(v).strip() if v is not None else ""


def valeurs_multiples(v):
    return [x.strip() for x in texte(v).split(SEPARATEUR) if x.strip()]


def entete_relation(rel, prop):
    return f"{rel['nom']} · {prop['label']}"


def _entete(ws, colonnes, couleur):
    """colonnes = [(texte, largeur, commentaire ou None, couleur ou None)]"""
    for i, (titre, largeur, note, coul) in enumerate(colonnes, start=1):
        c = ws.cell(row=1, column=i, value=titre)
        c.font = Font(bold=True, color="FFFFFF", name="Ubuntu")
        c.fill = PatternFill("solid", fgColor=coul or couleur)
        c.alignment = Alignment(vertical="center", wrap_text=True)
        if note:
            c.comment = Comment(note, "Ontologie", width=320, height=160)
        ws.column_dimensions[get_column_letter(i)].width = largeur
    ws.freeze_panes = "B2"
    ws.row_dimensions[1].height = 34


def _note_propriete(p):
    if p.get("valeurs"):
        debut = "Plusieurs valeurs possibles, séparées par « ; ».\n" if p.get("multiple") else "Une valeur (liste déroulante).\n"
        return debut + "Valeurs : " + " · ".join(p["valeurs"])
    if p.get("reference"):
        return f"id d'un nœud {p['reference']} (ex. ACT-001)."
    return "Texte libre."


def construire_classeur(schema, noeuds, relations):
    wb = Workbook()
    familles = schema["familles"]
    par_cle = {f["cle"]: f for f in familles}

    # Lisez-moi
    lm = wb.active
    lm.title = "Lisez-moi"
    lm.column_dimensions["A"].width = 120
    lignes = [
        ("Ontologie sécurité de l'IA — format v2", "titre"),
        ("", None),
        ("1. Un onglet par famille de nœuds : " + ", ".join(f["onglet"] for f in familles) + ".", None),
        ("   Colonnes obligatoires : id (avec le préfixe de la famille) et nom. Description conseillée. Source = référence exacte (article, clause).", None),
        ("   Les colonnes suivantes sont les propriétés de la famille : liste déroulante quand une seule valeur est permise,", None),
        ("   plusieurs valeurs séparées par « ; » quand l'en-tête l'indique (survoler l'en-tête pour voir les valeurs permises).", None),
        ("2. Onglet « Relations » : une ligne par lien (id source, relation, id cible). Les noms se remplissent seuls.", None),
        ("   Les colonnes « relation · propriété » ne concernent que la relation de la ligne : remplir uniquement celles de cette relation.", None),
        ("3. Onglet « Règles » : relations autorisées et propriétés avec leurs valeurs. À ne pas modifier ici (voir ontologie/schema.json).", None),
        ("4. Import : .venv/bin/python outils/importer.py — vérifie tout puis met à jour la maquette.", None),
        ("   Ajout d'un référentiel : .venv/bin/python outils/ajouter_lot.py ontologie/lots/<lot>.json", None),
    ]
    for t, style in lignes:
        lm.append([t])
        if style == "titre":
            lm.cell(row=lm.max_row, column=1).font = Font(bold=True, size=14, color="046201", name="Roboto Slab")

    # Listes (cachée) : sources des listes déroulantes
    wl = wb.create_sheet("Listes")
    wl.sheet_state = "hidden"
    colonnes_listes = {}

    def plage_liste(nom, valeurs):
        if nom in colonnes_listes:
            return colonnes_listes[nom]
        col = len(colonnes_listes) + 1
        lettre = get_column_letter(col)
        wl.cell(row=1, column=col, value=nom)
        for i, v in enumerate(valeurs, start=2):
            wl.cell(row=i, column=col, value=v)
        colonnes_listes[nom] = f"=Listes!${lettre}$2:${lettre}${len(valeurs) + 1}"
        return colonnes_listes[nom]

    def valider(ws, colonne, nom_liste, valeurs, titre):
        dv = DataValidation(type="list", formula1=plage_liste(nom_liste, valeurs), allow_blank=True,
                            showErrorMessage=True, errorTitle=titre, error="Choisis une valeur de la liste.")
        ws.add_data_validation(dv)
        lettre = get_column_letter(colonne)
        dv.add(f"{lettre}2:{lettre}{LIGNES_MAX}")

    # Onglets des familles
    for f in familles:
        ws = wb.create_sheet(f["onglet"])
        couleur = COULEUR_FAMILLE.get(f["cle"], "046201")
        colonnes = [(t, l, None, None) for _, t, l in COLONNES_BASE]
        for p in f["proprietes"]:
            titre = p["label"] + (" (plusieurs ;)" if p.get("multiple") else "")
            colonnes.append((titre, 24 if p.get("valeurs") else 30, _note_propriete(p), None))
        _entete(ws, colonnes, couleur)
        for i, p in enumerate(f["proprietes"], start=len(COLONNES_BASE) + 1):
            if p.get("valeurs") and not p.get("multiple"):
                valider(ws, i, f"{f['cle']}.{p['cle']}", p["valeurs"], p["label"])
        for n in (n for n in noeuds if n["famille"] == f["cle"]):
            ws.append([n["id"], n["nom"], n.get("description", ""), n.get("source", "")]
                      + [n.get("proprietes", {}).get(p["cle"], "") for p in f["proprietes"]])

    # Relations
    wr = wb.create_sheet("Relations")
    colonnes = [("source_id", 12, None, None), ("relation", 15, None, None), ("cible_id", 12, None, None),
                ("nom source (auto)", 34, None, "999999"), ("nom cible (auto)", 34, None, "999999")]
    cols_props = []
    for k, rel in enumerate(schema["relations"]):
        coul = COULEURS_RELATIONS[k % len(COULEURS_RELATIONS)]
        for p in rel["proprietes"]:
            titre = entete_relation(rel, p) + (" (plusieurs ;)" if p.get("multiple") else "")
            colonnes.append((titre, 20, f"Uniquement pour la relation « {rel['nom']} ».\n" + _note_propriete(p), coul))
            cols_props.append((rel, p))
    _entete(wr, colonnes, "046201")
    wr.freeze_panes = "D2"
    valider(wr, 2, "relations", [r["nom"] for r in schema["relations"]], "Relation inconnue")
    for i, (rel, p) in enumerate(cols_props, start=6):
        if p.get("valeurs") and not p.get("multiple"):
            valider(wr, i, f"rel.{rel['nom']}.{p['cle']}", p["valeurs"], p["label"])
    for i, r in enumerate(relations, start=2):
        wr.cell(row=i, column=1, value=r["source"])
        wr.cell(row=i, column=2, value=r["relation"])
        wr.cell(row=i, column=3, value=r["cible"])
        for j, (rel, p) in enumerate(cols_props, start=6):
            if rel["nom"] == r["relation"] and r.get("proprietes", {}).get(p["cle"]):
                wr.cell(row=i, column=j, value=r["proprietes"][p["cle"]])

    def recherche(cellule):
        f = '""'
        for fam in reversed(familles):
            f = f"IFERROR(VLOOKUP({cellule},'{fam['onglet']}'!$A:$B,2,FALSE),{f})"
        return "=" + f

    gris = Font(color="999999", italic=True)
    for r in range(2, LIGNES_MAX + 1):
        wr.cell(row=r, column=4, value=recherche(f"A{r}")).font = gris
        wr.cell(row=r, column=5, value=recherche(f"C{r}")).font = gris

    # Règles
    wg = wb.create_sheet("Règles")
    _entete(wg, [("relation", 16, None, None), ("de", 20, None, None), ("vers", 20, None, None),
                 ("lecture inverse", 24, None, None), ("propriétés de la relation", 90, None, None)], "6A4F9B")
    for rel in schema["relations"]:
        wg.append([rel["nom"], par_cle[rel["de"]]["label"], par_cle[rel["vers"]]["label"], rel["inverse"],
                   " | ".join(f"{p['label']}{' (plusieurs)' if p.get('multiple') else ''} : {' · '.join(p.get('valeurs', [])) or 'libre'}"
                              for p in rel["proprietes"])])
    wg.append([])
    wg.append(["famille", "préfixe", "onglet", "", "propriétés du nœud"])
    for c in range(1, 6):
        wg.cell(row=wg.max_row, column=c).font = Font(bold=True, color="046201")
    for f in familles:
        wg.append([f["label"], f["prefixe"], f["onglet"], "",
                   " | ".join(f"{p['label']}{' (plusieurs)' if p.get('multiple') else ''} : {' · '.join(p.get('valeurs', [])) or 'libre'}"
                              for p in f["proprietes"])])
    for row in wg.iter_rows(min_row=2):
        row[4].alignment = Alignment(wrap_text=True, vertical="top")

    wb.move_sheet("Listes", offset=len(wb.sheetnames))
    return wb


def lire_classeur(chemin, schema):
    """Renvoie (noeuds, relations, problemes). Chaque élément garde « ou » (onglet, ligne) pour les messages."""
    wb = load_workbook(chemin, read_only=True, data_only=True)
    problemes = []
    if "Noeuds" in wb.sheetnames:
        raise SystemExit("Ce fichier est encore au format v1 (onglet « Noeuds ») : lance d'abord outils/migrer_v2.py.")

    noeuds = []
    for f in schema["familles"]:
        if f["onglet"] not in wb.sheetnames:
            problemes.append(("erreur", f"Onglet « {f['onglet']} » introuvable"))
            continue
        ws = wb[f["onglet"]]
        lignes = ws.iter_rows(values_only=True)
        entetes = [texte(h).replace(" (plusieurs ;)", "") for h in next(lignes, [])]
        par_label = {p["label"]: p["cle"] for p in f["proprietes"]}
        base = {t: c for c, t, _ in COLONNES_BASE}
        inconnues = [h for h in entetes if h and h not in par_label and h not in base]
        if inconnues:
            problemes.append(("avertissement", f"{f['onglet']} : colonnes ignorées {', '.join(inconnues)}"))
        for num, ligne in enumerate(lignes, start=2):
            valeurs = {entetes[i]: texte(v) for i, v in enumerate(ligne) if i < len(entetes)}
            if not any(valeurs.values()):
                continue
            noeuds.append({
                "id": valeurs.get("id", ""), "famille": f["cle"], "nom": valeurs.get("nom", ""),
                "description": valeurs.get("description", ""), "source": valeurs.get("source", ""),
                "proprietes": {par_label[h]: v for h, v in valeurs.items() if h in par_label and v},
                "ou": f"{f['onglet']}, ligne {num}",
            })

    relations = []
    if "Relations" not in wb.sheetnames:
        problemes.append(("erreur", "Onglet « Relations » introuvable"))
        return noeuds, relations, problemes
    ws = wb["Relations"]
    lignes = ws.iter_rows(values_only=True)
    entetes = [texte(h).replace(" (plusieurs ;)", "") for h in next(lignes, [])]
    cols = {}
    for rel in schema["relations"]:
        for p in rel["proprietes"]:
            if entete_relation(rel, p) in entetes:
                cols[entetes.index(entete_relation(rel, p))] = (rel["nom"], p["cle"])
    for num, ligne in enumerate(lignes, start=2):
        src, rel, cib = (texte(ligne[i]) if i < len(ligne) else "" for i in range(3))
        if not (src or rel or cib):
            continue
        props, ailleurs = {}, []
        for i, (nom_rel, cle) in cols.items():
            v = texte(ligne[i]) if i < len(ligne) else ""
            if not v:
                continue
            if nom_rel == rel:
                props[cle] = v
            else:
                ailleurs.append(entetes[i])
        if ailleurs:
            problemes.append(("avertissement", f"Relations, ligne {num} : colonnes d'une autre relation ignorées ({', '.join(ailleurs)})"))
        relations.append({"source": src, "relation": rel, "cible": cib, "proprietes": props, "ou": f"Relations, ligne {num}"})
    return noeuds, relations, problemes


def sans_ou(elements):
    return [{k: v for k, v in e.items() if k != "ou"} for e in elements]
