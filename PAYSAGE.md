# Paysage

🇫🇷 Français · [🇬🇧 LANDSCAPE.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/LANDSCAPE.md)

Lecteurs de documents et bibliothèques d'OCR, comparés à `ocr-helper`. Les
notes vont de ⭐ (1) à ⭐⭐⭐⭐⭐ (5), évaluées sur la tâche d'`ocr-helper` :
transformer un tas mêlé de PDF et de scans en Markdown, sur votre propre
matériel, au sein d'une chaîne d'IA. Un outil conçu pour un autre usage n'est
pas pénalisé : la note reflète seulement l'adéquation à *celui-ci*.

`ocr-helper` n'entraîne aucun modèle et n'en livre aucun. Il aiguille entre des
modèles existants ; ce qu'il apporte, c'est la décision, prise par machine et
par document, et une chaîne qui finit toujours par une réponse.

## En un coup d'œil

<!-- TABLE:START -->
| OCR de documents | Tourne en local | PDF avec couche texte | Scans / mise en page / tableaux | Choisit le moteur selon la machine | Marche sans GPU | Installation légère | Suit l'état de l'art | Ergonomie pour l'IA |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **ocr-helper** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| Kreuzberg | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| PaddleOCR-VL | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Nemotron Parse | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Mistral OCR (API) | ⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Docling | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| Marker | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| MinerU | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| olmOCR | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Tesseract | ⭐⭐⭐⭐⭐ | ⭐ | ⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐ |
<!-- TABLE:END -->

## Carte de positionnement

<!-- FIGURE:START -->
Représentation 2D du tableau ci-dessus.

![Carte de positionnement](https://raw.githubusercontent.com/warith-harchaoui/ocr-helper/main/assets/paysage.png)

La carte est un résumé en 2D des 8 critères : à lire comme une forme, pas comme un classement. « ocr-helper » se situe dans le coin en haut à droite. Les axes se lisent **Horizontal : Simplicité ↔ Maîtrise** et **Vertical : Autonomie ↔ Adaptabilité**.

L'organisation des options sur l'axe horizontal révèle une tension entre la facilité d'utilisation et la capacité à gérer des tâches complexes. Les solutions positionnées à gauche privilégient une approche plus simple, souvent au détriment de la maîtrise des formats ou des mises en page sophistiquées. À l'opposé, celles à droite excellent dans la gestion de scénarios exigeants, notamment grâce à une grande flexibilité dans le choix des moteurs et une capacité à produire des documents structurés. Le leader, ocr-helper, se distingue en maîtrisant ces deux aspects, mais d'autres options comme olmOCR et MinerU se positionnent également à droite, bien qu'avec un accent plus marqué sur la maîtrise que sur la simplicité.

L'axe vertical met en évidence un compromis entre une utilisation autonome, nécessitant peu d'intervention humaine et une capacité à s'adapter à des environnements variés. Les options regroupées en haut de la carte se distinguent par leur adaptabilité, capable de gérer des situations imprévues ou des formats atypiques. À l'inverse, celles en bas privilégient une approche plus autonome, souvent au prix d'une moindre flexibilité. Ici encore, ocr-helper se démarque, mais Kreuzberg, Mistral OCR (API) et Docling partagent cette même capacité d'adaptation.

On observe ainsi une concentration des solutions dans la partie droite de la carte, témoignant d'une prédominance de l'approche axée sur la maîtrise. Cependant, les options regroupées en bas à droite, comme PaddleOCR-VL, Nemotron Parse, Marker, MinerU et olmOCR, se distinguent par leur orientation vers l'autonomie, tandis que Tesseract, seul en bas à gauche, représente une option privilégiant la simplicité avant tout.
<!-- FIGURE:END -->

## Positionnement

L'OCR de documents est un domaine étonnamment actif. Des lecteurs
vision-langage qui n'existaient pas il y a deux ans dominent aujourd'hui les
bancs d'essai publics (OmniDocBench, olmOCR-Bench), et le classement change tous
les quelques mois : PaddleOCR-VL, MinerU, Nemotron Parse, olmOCR, dots.ocr ont
chacun mené un temps. Une chaîne qui en fige un est dépassée à sa sortie
suivante.

`ocr-helper` est fait pour ce mouvement. **Nous reprenons régulièrement ce qui
se fait de mieux en open source et tourne en local**, nous le mesurons sur nos
propres documents et notre matériel, et nous l'insérons dans la chaîne ; chaque
appelant profite du meilleur lecteur sans changer une ligne. Les moteurs du
tableau sont le choix du moment, pas un choix définitif. `CONTRIBUTING.md` dit
ce que demande le remplacement de l'un d'eux.

Le choix du moment, et pourquoi :

- **D'abord la couche texte, avec Kreuzberg.** La plupart des PDF portent leur
  texte. Le lire est exact et prend environ une seconde ; transformer ces pages
  en images pour qu'un modèle les relise serait plus lent et moins fidèle. Les
  lecteurs uniquement vision-langage (PaddleOCR-VL, Nemotron Parse) ont une
  note basse dans cette colonne pour cette seule raison ; olmOCR fait un peu
  mieux, car il donne au modèle le texte propre de la page comme point
  d'appui.
- **Nemotron Parse sur un GPU NVIDIA.** Servi par vLLM, il lit l'image d'une
  page en Markdown, avec boîtes et classes, les tableaux en LaTeX. Sa fiche ne
  prend en charge que Linux sur GPU NVIDIA, d'où une étoile sans GPU.
- **PaddleOCR-VL sur Apple Silicon.** PaddleOCR documente les puces M1 à M4,
  dans le processus (PaddlePaddle, processeur) ou avec l'étage vision-langage
  sur un serveur MLX-VLM. Dans le processus, il a été mesuré ici à environ 75 s
  par page : quelques pages seulement.
- **Mistral OCR, seulement sur demande.** Rapide et bon, mais le document
  quitte la machine ; l'étoile unique de « Tourne en local » est tout le sens de
  cette colonne.
- **Le PaddleOCR classique de Kreuzberg en dernier.** PP-OCR sur ONNX Runtime
  tourne sur n'importe quel processeur, et la chaîne a besoin d'un moteur qui
  répond toujours.

Docling, Marker et MinerU sont des chaînes complètes de conversion de
documents, avec leurs propres modèles de mise en page. Ce sont de bonnes
solutions quand on veut un seul outil et qu'on accepte son choix de modèle ;
`ocr-helper` reste plus petit et laisse le matériel décider.

## Quand choisir quoi

- **`ocr-helper`** : un tas mêlé de PDF et de scans, lu en local, sur la machine
  où le code se trouve, en gardant la trace du moteur qui a lu quoi.
- **Kreuzberg seul** : des PDF avec couche texte et des formats bureautiques,
  avec l'OCR classique pour le scan occasionnel ; l'installation la plus légère.
- **PaddleOCR-VL / Nemotron Parse seuls** : vous connaissez le matériel et ne
  lisez que des scans.
- **Mistral OCR** : le document peut quitter la machine et vous voulez de la
  vitesse sans GPU.
- **Docling / Marker / MinerU** : une seule chaîne de conversion, avec figures,
  équations et ordre de lecture traités par ses propres modèles.
- **olmOCR** : la conversion par lots de grandes collections de PDF sur un
  serveur à GPU.
- **Tesseract** : l'OCR en texte brut de pages imprimées propres, rien de plus.

## Sources et date de relevé

**Relevé du 2026-12-01.** Les étoiles sont un jugement sur l'adéquation à la
tâche d'`ocr-helper`, pas un banc d'essai : les chiffres de précision publiés
par chaque éditeur reposent sur des jeux de test différents et ne se comparent
pas, donc la précision n'est pas notée ici.

Versions et dates lues dans les métadonnées PyPI de chaque projet
(`https://pypi.org/pypi/<nom>/json`) le 2026-12-01 :

| Projet | Dernière version | Publiée le |
| --- | --- | --- |
| `kreuzberg` | 4.10.4 | 2026-09-21 |
| `paddleocr` | 3.7.0 | 2026-06-11 |
| `docling` | 2.155.0 | 2026-11-30 |
| `marker-pdf` | 2.2.1 | 2026-11-27 |
| `mineru` | 4.2.3 | 2026-11-16 |
| `olmocr` | 0.4.27 | 2026-03-12 |
| `pytesseract` | 0.3.13 | 2024-08-16 |
| `mistralai` | 3.10.0 | 2026-11-30 |
| `vllm` | 0.34.0 | 2026-11-16 |

D'où viennent les autres affirmations :

- **75 s par page pour PaddleOCR-VL dans le processus** : mesuré le 2026-12-01
  sur un Mac Apple Silicon partagé, sur le processeur, chargement du modèle
  compris (une page en 70 s à chaud, trois pages en 219 s). La même page a
  pris 207 s pendant qu'un autre modèle tournait sur la machine : sur le
  processeur, ce chiffre est un plancher, pas une promesse.
- **Matériel et protocole de Nemotron Parse** : sa fiche sur Hugging Face
  (`nvidia/NVIDIA-Nemotron-Parse-2.0`, licence OpenMDW-1.1), qui renvoie aussi
  au plus récent `nvidia/Nemotron-3.5-Parse`. Pas exécuté ici, faute de machine
  NVIDIA : le client est testé contre le format de requête et de sortie
  documenté.
- **PaddleOCR-VL sur Apple Silicon** : la documentation de PaddleOCR 3.7 sur le
  pipeline `PaddleOCRVL` et son backend `mlx-vlm-server`.
- **Les notes d'`ocr-helper` lui-même** : ce dépôt en version 0.1.0.

Laissé volontairement à l'appréciation plutôt que sourcé : les colonnes *Suit
l'état de l'art* et *Ergonomie pour l'IA*, et l'ordre des recommandations
ci-dessus.

## Idées à reprendre

- **Docling — un seul modèle de document pour tous les formats.** Son
  `DoclingDocument` garde titres, tableaux et figures comme structure plutôt que
  comme texte Markdown. Rendre cette structure à côté du Markdown permettrait de
  citer une cellule de tableau plutôt qu'une ligne.
- **olmOCR — un banc d'essai qu'on peut lancer.** olmOCR-Bench livre des tests
  unitaires par page (« cette phrase vient avant celle-là »). Un petit jeu privé
  du même genre transformerait « le meilleur disponible » en un chiffre à chaque
  remplacement.
- **Marker — des relais page par page.** Une page que la voie rapide lit mal est
  relue par un modèle plus fort, page par page et non document par document. La
  chaîne d'ici décide aujourd'hui par document.
