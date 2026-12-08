"""Serveur local de la maquette : fichiers statiques + couche LLM facultative pour la normalisation.

La clé d'API reste côté serveur (jamais dans la page). Configuration par variables d'environnement
ou par un fichier .env à la racine du projet :
  LLM_FOURNISSEUR = local | openai | anthropic  (par défaut : LLM local détecté, sinon la clé présente)
  LOCAL_URL, LOCAL_MODEL            (LLM local compatible OpenAI : Ollama http://127.0.0.1:11434/v1,
                                     LM Studio http://127.0.0.1:1234/v1, mlx_lm.server…)
  OPENAI_API_KEY, OPENAI_MODEL      (défaut : gpt-4o-mini)
  ANTHROPIC_API_KEY, ANTHROPIC_MODEL (défaut : claude-haiku-5-5)
Sans clé, /api/normaliser répond 503 et la maquette se contente de la normalisation par règles.

Usage : python3 maquette/serveur.py [port]   (port par défaut : 5180, écoute sur 127.0.0.1 seulement)
"""
import json
import os
import sys
import urllib.error
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent


def charger_env():
    fichier = RACINE / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.strip().startswith("#"):
                cle, val = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


charger_env()


def detecter_local():
    """Cherche un LLM local compatible OpenAI (URL imposée, sinon Ollama puis LM Studio) et son premier modèle."""
    urls = [os.environ["LOCAL_URL"]] if os.environ.get("LOCAL_URL") else ["http://127.0.0.1:11434/v1", "http://127.0.0.1:1234/v1"]
    for url in urls:
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/models", timeout=1.5) as rep:
                modeles = [m["id"] for m in json.load(rep).get("data", [])]
            modele = os.environ.get("LOCAL_MODEL") or (modeles[0] if modeles else "")
            if modele:
                return {"fournisseur": "local", "modele": modele, "url": url.rstrip("/")}
        except Exception:
            continue
    return None


def configuration():
    choix = os.environ.get("LLM_FOURNISSEUR", "").lower()
    if choix in ("", "local"):
        local = detecter_local()
        if local or choix == "local":
            return local
    if not choix:
        choix = "openai" if os.environ.get("OPENAI_API_KEY") else "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else ""
    if choix == "openai" and os.environ.get("OPENAI_API_KEY"):
        return {"fournisseur": "openai", "modele": os.environ.get("OPENAI_MODEL", "gpt-4o-mini")}
    if choix == "anthropic" and os.environ.get("ANTHROPIC_API_KEY"):
        return {"fournisseur": "anthropic", "modele": os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")}
    return None


CONSIGNE = """Tu prépares une recherche par mots-clés dans une ontologie de sécurité de l'IA \
(AI Act, ISO/IEC 42001, NIST AI RMF, MITRE ATLAS, OWASP). Les nœuds sont en français, certaines descriptions en anglais.
Contexte : les questions viennent de RSSI, DPO et juristes d'entreprise sur la sécurité et la conformité des systèmes d'IA.
« Copilote », « assistant », « chatbot », « agent » désignent des systèmes d'IA générative ; « maison » ou « interne » veut dire
développé ou hébergé par l'entreprise.
Pour chaque mot ou expression porteur de sens de la question, donne au plus 4 équivalents utiles à la recherche :
synonymes français, traduction anglaise, forme canonique, sigle développé, orthographe corrigée.
N'ajoute aucun concept absent de la question. Ignore les mots interrogatifs et les mots vides.
Indique aussi la famille de nœuds recherchée si elle est claire : mesure, evenement (risque, menace, attaque),
socle (référentiel, norme, article), acteur, actif, pilotage (KPI), sinon null.
Réponds uniquement par un objet JSON de la forme :
{"expressions": [{"texte": "mot ou expression de la question", "equivalents": ["...", "..."]}], "famille": "mesure"}"""


def appeler_llm(question, conf):
    if conf["fournisseur"] in ("openai", "local"):
        url = (conf["url"] if conf["fournisseur"] == "local" else "https://api.openai.com/v1") + "/chat/completions"
        corps = {"model": conf["modele"], "temperature": 0, "response_format": {"type": "json_object"},
                 "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": question}]}
        entetes = {"Content-Type": "application/json"}
        if conf["fournisseur"] == "openai":
            entetes["Authorization"] = f"Bearer {os.environ['OPENAI_API_KEY']}"
    else:
        url = "https://api.anthropic.com/v1/messages"
        corps = {"model": conf["modele"], "max_tokens": 1024, "temperature": 0, "system": CONSIGNE,
                 "messages": [{"role": "user", "content": question}]}
        entetes = {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                   "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=json.dumps(corps).encode(), headers=entetes, method="POST")
    with urllib.request.urlopen(req, timeout=90 if conf["fournisseur"] == "local" else 20) as rep:
        donnees = json.load(rep)
    texte = (donnees["choices"][0]["message"]["content"] if conf["fournisseur"] in ("openai", "local")
             else "".join(b.get("text", "") for b in donnees.get("content", [])))
    texte = texte.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(texte)


class Gestionnaire(SimpleHTTPRequestHandler):
    cache = {}

    def envoyer_json(self, code, objet):
        corps = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")   # toujours la dernière version des scripts
        super().end_headers()

    def do_GET(self):
        if self.path.startswith("/api/statut"):
            conf = configuration()
            return self.envoyer_json(200, {"llm": bool(conf), **(conf or {})})
        return super().do_GET()

    def do_POST(self):
        if not self.path.startswith("/api/normaliser"):
            return self.envoyer_json(404, {"erreur": "inconnu"})
        conf = configuration()
        if not conf:
            return self.envoyer_json(503, {"erreur": "Aucun LLM disponible : lance un LLM local (Ollama, LM Studio) ou configure une clé d'API."})
        try:
            longueur = int(self.headers.get("Content-Length", 0))
            question = json.loads(self.rfile.read(longueur) or b"{}").get("question", "").strip()[:2000]
            if not question:
                return self.envoyer_json(400, {"erreur": "question vide"})
            if question not in self.cache:
                self.cache[question] = appeler_llm(question, conf)
            return self.envoyer_json(200, {**self.cache[question], "fournisseur": conf["fournisseur"], "modele": conf["modele"]})
        except urllib.error.HTTPError as e:
            return self.envoyer_json(502, {"erreur": f"{conf['fournisseur']} a répondu {e.code}", "detail": e.read().decode()[:300]})
        except Exception as e:  # réseau, JSON invalide…
            return self.envoyer_json(502, {"erreur": str(e)[:300]})

    def log_message(self, fmt, *args):
        sys.stderr.write("%s\n" % (fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5180
    conf = configuration()
    print(f"Maquette sur http://127.0.0.1:{port} — couche LLM : "
          f"{conf['fournisseur'] + ' / ' + conf['modele'] if conf else 'désactivée (aucun LLM local ni clé)'}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), partial(Gestionnaire, directory=str(ICI))).serve_forever()
