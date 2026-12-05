# OCR Helper

[🇫🇷](https://github.com/warith-harchaoui/ocr-helper/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/ocr-helper/blob/main/README.md)

[![CI](https://github.com/warith-harchaoui/ocr-helper/actions/workflows/ci.yml/badge.svg)](https://github.com/warith-harchaoui/ocr-helper/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://github.com/warith-harchaoui/ocr-helper/blob/main/LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#) [![Local-first](https://img.shields.io/badge/local--first-Kreuzberg%20%2B%20VLM%20locaux-brightgreen.svg)](#la-promesse)

`OCR Helper` fait partie d'une collection de bibliothèques appelée `AI Helpers`, développée pour construire de l'intelligence artificielle.

[🌍 AI Helpers](https://deraison.ai/ai-helpers)

OCR Helper lit un PDF ou une image en Markdown, avec le meilleur OCR dont dispose la machine où il tourne. Un PDF qui porte son propre texte est lu exactement par Kreuzberg. Un scan part vers le lecteur vision-langage local adapté au matériel : Nemotron Parse sur un GPU NVIDIA, PaddleOCR-VL sur un Mac Apple Silicon. Le PaddleOCR classique de Kreuzberg clôt la chaîne sur n'importe quelle machine, et Mistral OCR ne s'y ajoute que si vous le demandez.

Laissez une [⭐️](https://github.com/warith-harchaoui/ocr-helper) sur GitHub si mon aide le mérite.

OCR Helper est jeune (0.1.0, alpha). Chaque modification passe par des tests automatiques et l'intégration continue, et les versions suivent le [versionnage sémantique](https://semver.org/lang/fr/). Il s'appuie sur [`os-helper`](https://github.com/warith-harchaoui/os-helper), le socle commun de la suite, qui lui dit aussi quel accélérateur porte la machine.

## La promesse

OCR Helper est **local d'abord**, par conception. Trois cas, honnêtement :

1. **Local par défaut.** La couche texte d'un PDF, PaddleOCR-VL, Nemotron Parse
   et le PaddleOCR classique tournent tous sur votre machine (ou sur un serveur
   de modèle que vous lancez vous-même). **Aucune télémétrie, aucun compte,
   aucune dépendance à un service en ligne.**
2. **La seule réserve : les poids des modèles.** PaddleOCR-VL et le PaddleOCR
   de Kreuzberg téléchargent leurs poids **une fois**, au premier usage, puis
   fonctionnent hors ligne. Nemotron Parse est téléchargé par le serveur vLLM
   que vous lancez.
3. **Votre décision.** Mistral OCR envoie le document à l'API de Mistral. Il ne
   s'exécute que si vous passez `cloud=True` (`--cloud`) : une
   `MISTRAL_API_KEY` posée dans votre environnement pour un autre outil ne vaut
   pas consentement.

## Documentation

[🗺️ Paysage](https://github.com/warith-harchaoui/ocr-helper/blob/main/PAYSAGE.md)

[📋 Exemples](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXEMPLES.md)

## Toujours le meilleur OCR libre disponible

L'OCR de documents est un domaine étonnamment actif : de nouveaux modèles
ouverts sortent tous les quelques mois, et les bancs d'essai publics
(OmniDocBench, olmOCR-Bench) changent d'ordre à chaque fois. OCR Helper est
fait pour ce mouvement. **Nous reprenons régulièrement ce qui se fait de mieux
en open source et tourne en local**, nous le mesurons sur nos propres
documents et notre matériel, et nous l'insérons dans la chaîne ; chaque
appelant profite du meilleur lecteur sans changer une ligne.

Les moteurs ci-dessous sont le choix du moment, daté et justifié dans
[PAYSAGE.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/PAYSAGE.md) ;
[CONTRIBUTING.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/CONTRIBUTING.md)
dit ce que demande le remplacement de l'un d'eux.

## Fonctionnalités

Un seul appel, `read_document`, et un ordre fixe :

1. **Couche texte.** Kreuzberg lit le texte que le PDF porte déjà, sans OCR : exact, local, environ une seconde pour quelques pages. La plupart des PDF s'arrêtent là.
2. **Lecteur local.** Un scan (moins de 80 caractères par page) ou une image part vers le modèle adapté à l'accélérateur, détecté par `os_helper.gpu_vendor()` :

   | Accélérateur | Lecteur local | Fonctionnement |
   |---|---|---|
   | GPU NVIDIA | Nemotron Parse 2.0 | un serveur vLLM lancé une fois ; chaque page lui est envoyée en image |
   | Apple Silicon | PaddleOCR-VL 1.6 | dans le processus (PaddlePaddle, processeur), ou son étage vision-langage sur un serveur MLX-VLM |
   | autre | aucun | directement à l'étape 4 |

3. **Mistral OCR**, seulement avec `cloud=True` (CLI `--cloud`). Le document quitte alors la machine.
4. **Kreuzberg + PaddleOCR classique** (PP-OCR sur ONNX Runtime, processeur). Marche partout, répond toujours.

Un moteur absent, en échec ou à qui l'on confie plus de pages qu'il n'en lit en un temps raisonnable s'efface, et le suivant lit. Le résultat dit quel moteur a lu le document et combien de temps chacun a essayé.

PaddleOCR-VL dans le processus a été mesuré à environ **75 s par page** sur le processeur d'un Mac Apple Silicon, chargement du modèle compris. D'où un plafond par défaut de 6 pages pour lui (20 avec un serveur MLX-VLM), au-delà duquel la chaîne passe au moteur suivant.

**Cinq surfaces, une seule boîte à outils.** Tout ce qui précède est accessible comme :

- **Bibliothèque** : `import ocr_helper as ocrh`.
- **CLI** : `ocr-helper`, une seule ligne de commande, en click, toujours installée.
- **API HTTP** : application FastAPI (extra `[api]`), docs OpenAPI sur `/docs`.
- **MCP** : la même application FastAPI exposée par le Model Context Protocol
  (MCP), un standard qui permet à un agent d'IA d'appeler les fonctions d'un
  programme comme des outils (`ocr-helper-mcp`, extra `[mcp]`).
- **Interface** : un **Pupitre de lecture** dans le navigateur, sans étape de
  build, servi sur `GET /gui`. Voir ce que cette machine ferait d'un scan,
  déposer un document, lire le Markdown à côté de son rendu, le télécharger.
  Voir [GUI.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/GUI.md).

Pour le catalogue exhaustif des déclencheurs, voir
[TRIGGERS.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md).

## Comment ça marche

![Comment marche ocr-helper : un PDF ou une image en entrée, la couche texte puis le lecteur propre à la machine, du Markdown en sortie](https://raw.githubusercontent.com/warith-harchaoui/ocr-helper/main/assets/diagrams/comment-ca-marche.png)

## Installation

**Prérequis** : **Python 3.10 ou plus récent** et **git**, sur toutes les plateformes :

- 🍎 **macOS** ([Homebrew](https://brew.sh)) : `brew install python git`
- 🐧 **Ubuntu/Debian** : `sudo apt update && sudo apt install -y python3 python3-pip git`
- 🪟 **Windows** (PowerShell) : `winget install Python.Python.3.12 Git.Git`

Nous recommandons les environnements Python. Si vous ne savez pas en créer un : [🥸 Astuces techniques](https://deraison.ai/4ml/#install).

### Depuis PyPI (recommandé)

```bash
# Couche texte + OCR classique + les clients HTTP de Nemotron Parse et Mistral OCR
pip install ocr-helper

# Le lecteur Apple Silicon, dans le processus (PaddlePaddle, lourd)
pip install "ocr-helper[paddleocr-vl]"

# Surfaces optionnelles
pip install "ocr-helper[api]"       # surface HTTP FastAPI + interface
pip install "ocr-helper[mcp]"       # outils MCP (tire [api])
```

### Depuis les sources (sans PyPI)

```bash
git clone https://github.com/warith-harchaoui/ocr-helper.git
cd ocr-helper
pip install -e .

# Le lecteur Apple Silicon, dans le processus
pip install -e ".[paddleocr-vl]"

# Surfaces optionnelles
pip install -e ".[api]"
pip install -e ".[mcp]"
```

Sur une machine NVIDIA, lancez une fois le serveur du modèle (Linux, vLLM) :

```bash
vllm serve nvidia/NVIDIA-Nemotron-Parse-2.0 --dtype bfloat16 --max-num-seqs 8 \
    --limit-mm-per-prompt '{"image": 1}' --trust-remote-code --port 8000
```

## Prise en main rapide

Pour le catalogue complet des recettes, voir [📋 EXEMPLES.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXEMPLES.md).

```python
import ocr_helper as ocrh

# Que ferait cette machine d'un scan ? Rien n'est encore lu.
print(ocrh.plan()["chain"])
# ['paddleocr-vl', 'kreuzberg-paddle']      (sur un Mac Apple Silicon)

res = ocrh.read_document("scan.pdf", lang="fr", max_pages=60)
print(res["method"], res["read"], "/", res["pages"])
# paddleocr-vl 3 / 3
print(res["markdown"][:60])
# # Rapport annuel ...
```

## Exposition multi-surface

`ocr-helper` n'est pas qu'une bibliothèque : les mêmes fonctions sont exposées
en CLI, en surface HTTP FastAPI et en outils MCP :

```bash
# CLI (installée automatiquement)
ocr-helper plan
ocr-helper read scan.pdf --output scan.md --lang fr
ocr-helper read photo.jpg --json
ocr-helper read rapport.pdf --cloud

# Surface HTTP FastAPI + interface (extra [api])
pip install "ocr-helper[api]"
uvicorn ocr_helper.api:app --port 8000
# → docs OpenAPI sur http://localhost:8000/docs, interface sur http://localhost:8000/gui

# Outils MCP pour tout hôte agentique compatible (extra [mcp])
pip install "ocr-helper[mcp]"
ocr-helper-mcp
# → même app + un endpoint /mcp (fastapi-mcp), sur 127.0.0.1:8017
```

Image Docker (processeur seul : la chaîne est la couche texte, puis le
PaddleOCR classique, ou Mistral OCR quand une requête le demande) :

```bash
docker build -t ocr-helper .
docker run --rm -p 8000:8000 ocr-helper
```

Le **Pupitre de lecture** est servi par l'application FastAPI sur `GET /gui`.
Il parle **français et anglais** : `GET /gui?lang=fr|en` en choisit une, un
drapeau dans l'en-tête bascule de l'une à l'autre, et un code inconnu retombe
sur la langue par défaut. Chaque texte vit dans
[`ocr_helper/locales/fr/LC_MESSAGES/ocr_helper.po`](https://github.com/warith-harchaoui/ocr-helper/blob/main/ocr_helper/locales/fr/LC_MESSAGES/ocr_helper.po),
un catalogue `gettext` standard lu par `os_helper.Catalog`, le chargeur
commun à la suite. Les noms de moteurs restent écrits comme sur le fil.

### Configuration

| Variable | Défaut | Sens |
|---|---|---|
| `NEMOTRON_PARSE_URL` | `http://127.0.0.1:8000/v1` | le serveur vLLM |
| `NEMOTRON_PARSE_MODEL` | `nvidia/NVIDIA-Nemotron-Parse-2.0` | le modèle qu'il sert (`nvidia/Nemotron-3.5-Parse` est plus récent) |
| `PADDLEOCR_VL_SERVER_URL` | non posée | l'URL d'un `mlx_vlm.server` pour l'étage vision-langage de PaddleOCR-VL |
| `PADDLEOCR_VL_MODEL` | `PaddlePaddle/PaddleOCR-VL-1.6` | le modèle que ce serveur fait tourner |
| `MISTRAL_API_KEY` | non posée | lue seulement avec `cloud=True` |
| `MISTRAL_OCR_MODEL` | `mistral-ocr-latest` | |
| `MISTRAL_OCR_URL` | non posée | l'URL complète de la requête d'OCR ; l'emporte sur `MISTRAL_API_URL` |
| `MISTRAL_API_URL` | `https://api.mistral.ai` | la base, avec ou sans `/v1`, à laquelle s'ajoute `/v1/ocr` ; `https://api.eu.mistral.ai` garde les documents dans l'Union européenne |
| `OCR_HELPER_HOST`, `OCR_HELPER_PORT` | `127.0.0.1`, `8017` | le serveur HTTP + MCP |

### Pourquoi pas tout par Kreuzberg ?

Kreuzberg sait envoyer des pages à un modèle vision-langage
(`OcrConfig(vlm_config=LlmConfig(...))`), par un appel générique compatible
OpenAI. Aucun des deux modèles locaux n'y entre : Nemotron Parse exige
`skip_special_tokens: false` et un décodeur pour ses jetons de boîtes, et
PaddleOCR-VL a besoin de son propre étage de mise en page avant le modèle.
Kreuzberg fait donc ce qu'il fait le mieux, aux deux bouts de la chaîne, et
les deux modèles ont leurs propres sections dans `ocr_helper/main.py`.

### En tant que skill d'agent

`skills/ocr-helper/` empaquette ocr-helper comme **Claude Skill** *et* comme
**skill OpenCode**, pour qu'un agent puisse s'en servir à votre place. Voir
[`skills/README.md`](https://github.com/warith-harchaoui/ocr-helper/blob/main/skills/README.md)
pour l'installer, et
[`TRIGGERS.md`](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md)
pour le catalogue exhaustif des déclencheurs : `scripts/check_triggers.py`
garde la description du skill alignée sur lui, et la suite de tests échoue si
une capacité cesse d'y être nommée.

## Auteur

 - [Warith HARCHAOUI](https://linkedin.com/in/warith-harchaoui)

## Remerciements

Merci à [Mohamed Chelali](https://mchelali.github.io) et à [Bachir Zerroug](https://www.linkedin.com/in/bachirzerroug) pour des discussions fructueuses.

## Licence

Ce projet est sous licence BSD 3-Clause : voir le fichier [LICENSE](https://github.com/warith-harchaoui/ocr-helper/blob/main/LICENSE). Kreuzberg, PaddleOCR et les poids des modèles gardent leurs propres licences : vérifiez celle de Nemotron Parse (OpenMDW-1.1 sur Hugging Face) avant tout usage commercial.
