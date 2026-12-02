# Exemples OCR Helper

🇫🇷 Français · [🇬🇧 EXAMPLES.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXAMPLES.md)

Des recettes concrètes pour la surface publique d'`ocr-helper`. Chaque extrait
ci-dessous a été exécuté le 2026-12-01 sur un Mac Apple Silicon, sur trois
petits documents que le script de [Préparation](#préparation) reconstruit, et
les commentaires de sortie sont ce qui est revenu :

- `report.pdf` : une page qui porte son propre texte (trente lignes) ;
- `page.png` : l'image d'une page imprimée, trois lignes ;
- `scan.pdf` : la même image dans un PDF, sans couche texte.

Les durées dépendent de la machine et de ce qu'elle fait d'autre : la lecture
par PaddleOCR-VL ci-dessous a pris 207 s pendant qu'un autre modèle tournait,
70 s sur une machine au calme.

---

## Sommaire

1. [Préparation](#préparation)
2. [Que ferait cette machine d'un scan ?](#1-que-ferait-cette-machine-dun-scan-)
3. [Un PDF qui porte son texte](#2-un-pdf-qui-porte-son-texte)
4. [Un scan, et le moteur qui l'a lu](#3-un-scan-et-le-moteur-qui-la-lu)
5. [Forcer ou sauter le lecteur local](#4-forcer-ou-sauter-le-lecteur-local)
6. [Un long rapport : plafonner les pages](#5-un-long-rapport--plafonner-les-pages)
7. [Autoriser le cloud pour un document](#6-autoriser-le-cloud-pour-un-document)
8. [NVIDIA : Nemotron Parse derrière vLLM](#7-nvidia--nemotron-parse-derrière-vllm)
9. [Apple Silicon : PaddleOCR-VL par MLX-VLM](#8-apple-silicon--paddleocr-vl-par-mlx-vlm)
10. [Ligne de commande](#ligne-de-commande)
11. [API HTTP, MCP et interface](#api-http-mcp-et-interface)
12. [Dépannage](#dépannage)

---

## Préparation

```bash
# Couche texte + OCR classique + les clients HTTP de Nemotron Parse et Mistral OCR
pip install ocr-helper

# Le lecteur Apple Silicon, dans le processus (PaddlePaddle, lourd)
pip install "ocr-helper[paddleocr-vl]"
```

Les trois documents, construits à partir de rien (Pillow vient avec
`ocr-helper`) :

```python
from PIL import Image, ImageDraw, ImageFont

# page.png : texte noir sur blanc, comme la photo d'une page imprimée.
lines = ["Annual report 2026", "Revenue grew by 12 percent.", "The board met four times."]
img = Image.new("RGB", (1400, 120 + 70 * len(lines)), "white")
draw = ImageDraw.Draw(img)
font = ImageFont.load_default(size=44)
for i, line in enumerate(lines):
    draw.text((60, 60 + 70 * i), line, fill="black", font=font)
img.save("page.png")

# scan.pdf : la même image en page de PDF, donc un PDF sans couche texte.
img.save("scan.pdf", "PDF", resolution=150)
```

`report.pdf` est n'importe quel PDF exporté d'un traitement de texte ; celui
utilisé ici est la fixture `text_pdf` de `tests/test_local.py`.

Chaque extrait suivant part de :

```python
import ocr_helper as ocrh
```

## 1. Que ferait cette machine d'un scan ?

```python
p = ocrh.plan()
print(p)
# {'vendor': 'apple', 'local': 'paddleocr-vl', 'chain': ['paddleocr-vl', 'kreuzberg-paddle'], 'local_max_pages': 6}

print(ocrh.plan(vendor="nvidia", cloud=True)["chain"])
# ['nemotron-parse', 'mistral-ocr', 'kreuzberg-paddle']
```

`plan()` ne lit rien. `vendor` vient d'`os_helper.gpu_vendor()` sauf si vous le
passez, ce qui permet de voir ce que ferait une autre machine.

## 2. Un PDF qui porte son texte

```python
res = ocrh.read_document("report.pdf")
print(res["method"], res["read"], "/", res["pages"])
# text-layer 1 / 1
print(res["markdown"][:52])
# Line 0: the quick brown fox jumps over the lazy dog.
```

Aucun OCR n'a tourné : Kreuzberg a lu le texte que porte le PDF, en une
fraction de seconde.

## 3. Un scan, et le moteur qui l'a lu

```python
res = ocrh.read_document("scan.pdf", lang="en")
print(res["method"], res["read"], "/", res["pages"])
# paddleocr-vl 1 / 1
for t in res["tried"]:
    print(t["engine"], "read it" if t["ok"] else "stepped aside", t["seconds"], "s")
# text-layer stepped aside 0.2 s
# paddleocr-vl read it 207.08 s
print(res["markdown"])
# Annual report 2026
#
# Revenue grew by 12 percent.
#
# The board met four times.
```

La couche texte a été essayée en premier et n'a rien trouvé ; le scan a donc
suivi le plan de la recette 1.

## 4. Forcer ou sauter le lecteur local

```python
# Pas de lecteur local : directement le PaddleOCR classique de Kreuzberg, quelques secondes.
res = ocrh.read_document("scan.pdf", local="off", lang="en")
print(res["method"], [(t["engine"], t["ok"]) for t in res["tried"]])
# kreuzberg-paddle [('text-layer', False), ('kreuzberg-paddle', True)]
print(res["markdown"])
# Annual report 2026
#
# Revenue grew by 12 percent.
#
# The board met four times.

# Le lecteur local prend au plus N pages ; au-delà, la chaîne le saute.
res = ocrh.read_document("scan.pdf", local_max_pages=0, lang="en")
print(res["method"], [t["engine"] for t in res["tried"]])
# kreuzberg-paddle ['text-layer', 'kreuzberg-paddle']
```

Sur une page imprimée propre, l'OCR classique est aussi bon et bien plus
rapide. Les lecteurs vision-langage justifient leur temps sur la mise en page :
tableaux, colonnes, formules, écriture manuscrite.

## 5. Un long rapport : plafonner les pages

```python
res = ocrh.read_document("rapport-annuel.pdf", max_pages=60)
if res["truncated"]:
    print(f"{res['read']} pages lues sur {res['pages']}")
```

## 6. Autoriser le cloud pour un document

```python
res = ocrh.read_document("fax-flou.pdf", cloud=True, mistral_api_key="...")
```

Mistral OCR rejoint la chaîne après le lecteur local. Le document quitte la
machine : c'est pourquoi une clé dans l'environnement ne suffit jamais seule.

## 7. NVIDIA : Nemotron Parse derrière vLLM

Il faut une machine Linux avec un GPU NVIDIA, et le serveur du modèle lancé :

```bash
vllm serve nvidia/NVIDIA-Nemotron-Parse-2.0 --dtype bfloat16 --max-num-seqs 8 \
    --limit-mm-per-prompt '{"image": 1}' --trust-remote-code --port 8000
```

```bash
ocr-helper read scan.pdf                    # le plan choisit nemotron-parse
NEMOTRON_PARSE_URL=http://gpu-box:8000/v1 ocr-helper read scan.pdf --local nemotron-parse
```

Non exécuté pour cette page, faute de machine NVIDIA. Le client est testé
contre le format de requête et de sortie documenté.

## 8. Apple Silicon : PaddleOCR-VL par MLX-VLM

L'étage vision-langage passe sur le GPU par un serveur MLX-VLM ; le plafond de
pages passe de 6 à 20 :

```bash
pip install "mlx-vlm>=0.3.11" && mlx_vlm.server --port 8111
PADDLEOCR_VL_SERVER_URL=http://localhost:8111/ ocr-helper read scan.pdf
```

Non mesuré pour cette page.

## Ligne de commande

Une seule ligne de commande, en click, installée avec le paquet.

```bash
$ ocr-helper plan
accelerator: apple
local reader: paddleocr-vl (up to 6 pages)
scan chain: paddleocr-vl -> kreuzberg-paddle

$ ocr-helper plan --local off --cloud
accelerator: not probed
local reader: none
scan chain: mistral-ocr -> kreuzberg-paddle

$ ocr-helper read report.pdf --output report.md
report.pdf: 1/1 page(s) read by text-layer

$ ocr-helper read page.png --local off
Annual report 2026 Revenue grew by 12 percent. The board met four times.
page.png: 1/1 page(s) read by kreuzberg-paddle

$ ocr-helper read scan.pdf --json            # moteur, pages, moteurs essayés
$ ocr-helper read scan.pdf --cloud           # autoriser Mistral OCR (MISTRAL_API_KEY)
```

La sortie standard ne porte que le Markdown, donc
`ocr-helper read scan.pdf > scan.md` donne un fichier pur ; la ligne qui dit
quel moteur a lu part sur la sortie d'erreur. Le code de sortie vaut 1 quand
aucun moteur n'a pu lire le document.

## API HTTP, MCP et interface

Les mêmes fonctions, en HTTP, derrière l'extra `[api]` :

```bash
pip install "ocr-helper[api]"
uvicorn ocr_helper.api:app --port 8000
```

```bash
$ curl -s http://localhost:8000/health
{"status":"ok"}

$ curl -s "http://localhost:8000/plan?local=off"
{"vendor":null,"local":null,"chain":["kreuzberg-paddle"],"local_max_pages":60}

$ curl -s -F 'file=@report.pdf' http://localhost:8000/read
{"markdown":"Line 0: the quick brown fox ...","pages":1,"read":1,"method":"text-layer",...}
```

`GET /gui` sert le **Pupitre de lecture** : voir le plan, déposer un document,
lire le Markdown à côté de son rendu ; voir
[GUI.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/GUI.md).
Et `ocr-helper-mcp` (extra `[mcp]`) republie les routes de l'application comme
outils MCP pour un hôte agentique :

```bash
pip install "ocr-helper[mcp]"
ocr-helper-mcp
# même app, plus un endpoint /mcp, sur 127.0.0.1:8017
```

## Dépannage

**`method` vaut `paddleocr-vl` mais la lecture a pris des minutes.** C'est
PaddleOCR-VL sur le processeur. Faites tourner son étage vision-langage sur un
serveur MLX-VLM (recette 8), baissez le plafond avec `local_max_pages`, ou
passez `local="off"` pour des pages imprimées propres.

**Un scan a été lu par `kreuzberg-paddle` sur un Mac.** Regardez
`res["tried"]`. Si `paddleocr-vl` n'y est pas, le document dépassait le
plafond ; s'il y est et s'est effacé, l'extra `[paddleocr-vl]` manque (lancez
avec `-v` pour voir la ligne de journal).

**Nemotron Parse n'est jamais utilisé sur une machine NVIDIA.** Le serveur ne
répond pas sur `NEMOTRON_PARSE_URL` ; la chaîne lui laisse trois secondes pour
se connecter et passe à la suite.

**`Error: document: not a PDF, PNG or JPEG`.** Le type se lit dans les octets,
pas dans l'extension : un `.pdf` qui est en réalité du HTML est refusé.

Voir [TRIGGERS.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md)
pour le catalogue complet des formulations, commandes et types de fichiers.
