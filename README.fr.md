# Faire progresser l'intégration des données, l'innovation et les capacités en Afrique

**Programme d'apprentissage en ligne de la Commission économique pour l'Afrique de l'ONU : parcours 1 et parcours 2**

[English](README.md) · **Français**

Un seul dépôt, deux parcours, une seule façon de l'utiliser : un site de cours lisible
(servi par GitHub Pages depuis `docs/`, avec un sélecteur de parcours 1 / parcours 2 et un
sélecteur de langue EN | FR dans la barre du haut) et les carnets d'accompagnement exécutables des
deux parcours (une paire Python + R par module, soit vingt paires au total) que chaque participant
obtient d'un simple `git clone`. Dirigez les gens vers le site : ses liens « Run it » et les étapes
d'installation de son chapitre 2 les ramènent directement dans ce même dépôt.

- **Parcours 1 : intégration des données, normes, métadonnées et qualité.** Construit la discipline
  et le pipeline : ingérer trois sources inconsistantes de type partenaire, les harmoniser sur les
  P-codes et les étiquettes HXL, documenter, valider et publier. Le carnet du module 9 écrit
  directement `data/processed/track2_dataset.csv`, l'entrée littérale que suppose le parcours 2, et
  non une entrée simplement racontée.
- **Parcours 2 : visualisation, hubs analytiques et IA responsable.** Prend ce jeu de données publié
  et le mène du graphique à la carte interactive, au tableau de bord, à la prévision, puis à un hub
  analytique encadré par une IA responsable.

## Langues : anglais et français

Tout le contenu existe en anglais et en français.

- **Site** : le sélecteur **EN | FR** de la barre du haut change la langue de toute la page, sans
  rechargement. Le lien `?lang=fr` ouvre directement le site en français, et le choix est mémorisé
  dans le navigateur.
- **Carnets** : `notebooks/` (anglais) et `notebooks-fr/` (français). Seul le texte en markdown est
  traduit ; le code, les sorties et les commentaires de code restent identiques. Quand le site est en
  français, ses liens « Run it » et « Open in Colab » pointent vers `notebooks-fr/`.
- **PDF** : `docs/pdf/` contient les trois PDF en anglais et leurs trois versions `-fr.pdf`.
- **README** : ce fichier et `data/README.fr.md`.

Le français est un premier jet qui doit être relu par une personne de langue maternelle française.
Tout se corrige à un seul endroit par type de contenu :

| Contenu | Fichier à modifier | Commande pour appliquer |
|---|---|---|
| Site | `i18n/fr_site.json` (clé = bloc anglais, valeur = français) | `python3 build_i18n.py` |
| Carnets | `i18n/notebooks_fr.json` (clé = paragraphe anglais, valeur = français) | `python3 build_fr_notebooks.py` |
| PDF | (aucun : générés à partir du site) | `python3 build_pdfs.py` |

`python3 build_i18n.py --check` et `python3 build_fr_notebooks.py --check` listent les blocs
anglais qui n'ont pas encore de traduction. Le glossaire adopté (parcours, unité, semaine, projet
final, tableau de bord, IA responsable, etc.) est dans `i18n/glossary.md`.

## Télécharger en PDF

Le site a un menu **PDF** dans la barre du haut avec trois téléchargements : le cours complet, le
parcours 1 seul et le parcours 2 seul, dans la langue affichée. Les fichiers se trouvent dans
`docs/pdf/` et sont servis avec le site. Ils montrent côte à côte le code Python et R et omettent la
navigation. L'impression du navigateur (Ctrl/Cmd+P) utilise la même mise en page. Après une
modification du site, reconstruisez les PDF et validez-les :

```bash
pip install playwright && playwright install chromium
python3 build_pdfs.py
```

## Productivité statistique augmentée par l'IA

Les deux parcours comprennent un volet d'IA augmentée : schémas de flux de travail, modèles de
prompts, défis pratiques (le défi du jeu de données désordonné, du prompt au tableau de bord, le défi
de prévision, la note d'orientation en 60 minutes), un cadre éthique et un cadre de mise en œuvre et
d'évaluation. Sur le site, repérez les encadrés violets **Volet IA augmentée**, ainsi que l'annexe A
(guide des prompts) et l'annexe B (éthique, mise en œuvre, évaluation) de chaque parcours. Toutes les
données des exercices sont synthétiques et documentées dans `data/README.fr.md`. Les chiffres de gain
de temps des schémas sont des illustrations, pas des mesures.

## Démarrage rapide

```bash
git clone https://github.com/tech-acs/Capacity-Building-and-Sustainability.git
cd Capacity-Building-and-Sustainability

# 1. Environnement Python (un seul venv, pour les deux parcours)
python3 -m venv track2-env && source track2-env/bin/activate
pip install -r environment/requirements.txt
python3 -m ipykernel install --user --name track2 --display-name "Python (track2)"

# 2. Environnement R (facultatif, nécessaire seulement pour les carnets r.ipynb et les applications de tableau de bord)
Rscript environment/install.R

# 3a. Voie rapide : parcours 2 seul, directement vers le jeu de données traité
python3 data/make_sample_data.py

# 3b. Voie lente : faire d'abord le parcours 1, comme le ferait une vraie cohorte
python3 data/make_track1_sources.py
# puis suivre dans l'ordre notebooks/track1/module-01... jusqu'à module-09... ;
# le module 9 publie lui-même data/processed/track2_dataset.csv

# 4. Lancer
jupyter lab notebooks-fr/    # carnets en français (ou notebooks/ pour l'anglais)
```

Ouvrez n'importe quel `python.ipynb` ou `r.ipynb` et exécutez-le de haut en bas : chaque carnet de
module du parcours 2 charge `data/processed/track2_dataset.csv`, quelle que soit la voie suivie à
l'étape 3. Le chapitre 2 du site (dans l'un ou l'autre parcours) présente cette même séquence avec les
tableaux de paquets requis et une référence de la structure du projet.

## Publier le site

1. Poussez ce dépôt vers `github.com/tech-acs/Capacity-Building-and-Sustainability` (c'est déjà le
   dépôt vers lequel pointe cette copie, aucune modification d'URL n'est nécessaire).
2. Dans **Settings → Pages**, réglez *Source* sur **Deploy from a branch**, la branche sur
   **master** et le dossier sur **`/docs`**. Enregistrez.
3. GitHub construit le site à l'adresse
   `https://tech-acs.github.io/Capacity-Building-and-Sustainability/` en une minute ou deux.

Chaque lien « Open on GitHub » / « Open in Colab » des deux parcours, les commandes `git clone` des
deux chapitres 2, l'icône GitHub de la barre du haut et le lien du pied de page sont tous générés à
partir de l'unique objet de configuration `REPO`, près du début du bloc `<script>` de
`docs/index.html` (`REPO.owner`, `REPO.name`, `REPO.branch`), déjà réglé sur ce dépôt. Si vous créez
une copie dérivée (fork) ou renommez le dépôt, c'est le seul endroit à modifier ; tous les liens
générés se mettent à jour à partir de lui.

## Ce qui est déjà exécuté, et ce qui ne l'est pas

Les **carnets Python sont pré-exécutés**, dans les deux parcours. Clonez le dépôt et ouvrez-en un :
les sorties (tableaux, graphiques, cartes, résultats de modèles, ou, pour le module 9 du parcours 1,
le jeu de données réellement publié) y sont déjà. Relancez-les vous-même pour confirmer, ou après
avoir branché de vraies données. Ils s'affichent aussi avec leurs sorties intactes directement dans
l'explorateur de fichiers de GitHub et dans Colab (via le lien « Open in Colab » du site du cours),
sans aucune installation locale.

Les **carnets R ne sont pas pré-exécutés** (ce dépôt a été construit dans un environnement sans pile
complète R + tidyverse + sf + shiny + pointblank). La syntaxe de chaque cellule R a été vérifiée avec
`Rscript` et reproduit ligne à ligne la cellule Python équivalente, déjà fonctionnelle, mais il vaut
mieux les exécuter vous-même la première fois. Si une carte folium/leaflet ne s'affiche pas dans votre
visionneuse de carnets, utilisez `File → Trust Notebook`, une invite Jupyter standard pour les
carnets exécutés ailleurs.

## Le jeu de données et le passage de relais entre les parcours

Chaque carnet du parcours 2 fonctionne immédiatement avec des données **synthétiques** : de vrais noms
de provinces et de districts du Rwanda, dans un schéma calqué sur le véritable passage de relais
NISR/HDX, mais chaque nombre est une sortie de `numpy.random` et chaque P-code porte un préfixe
manifestement faux, `SIM-`. Il y a deux façons de le produire, et elles concordent sur chaque nombre
parce que les deux partent de la même source initialisée (`data/_rwanda_synth.py`) :

- **Voie rapide** : `python3 data/make_sample_data.py` écrit directement
  `data/processed/track2_dataset.csv`.
- **Voie lente** : `python3 data/make_track1_sources.py` écrit trois exports bruts inconsistants et un
  répertoire de P-codes ; les dix carnets du parcours 1 aboutissent au pipeline du module 9, qui publie
  lui-même ce fichier exactement identique. Le carnet du module 9 compare même sa propre sortie à
  celle de la voie rapide pour le prouver.

Voir `data/README.fr.md` pour savoir exactement ce qui est fabriqué dans les deux voies, et comment
les orienter vers un véritable extrait du NISR et le véritable fichier de limites HDX. Les clés de
jointure et les noms de colonnes sont écrits en fonction du schéma, et non de la source précise, de
sorte que ce remplacement ne touche pas au code des carnets. Pour la liste complète des sources de
données africaines auxquelles ce jeu de données se généralise (autres instituts nationaux de
statistique, WorldPop, Banque mondiale, Afrobaromètre, et un guide du moissonnage web responsable),
voir le chapitre 3 du parcours 2 sur le site du cours.

## Carte des modules

**Parcours 1 : intégration des données, normes, métadonnées et qualité**

| # | Module | Unité | Semaine |
|---|---|---|---|
| 1 | Principes de l'intégration de données et paysage régional des données | A | 1 |
| 2 | Se connecter à plusieurs sources et en extraire les données (+ extension) | A | 2 |
| 3 | Normes de données essentielles utilisées dans le système des Nations Unies | B | 3 |
| 4 | Appliquer les normes en pratique : harmoniser des données régionales de sources multiples | B | 4 |
| 5 | Notions fondamentales sur les métadonnées : pourquoi documenter les données | C | 5 |
| 6 | Construire des catalogues de métadonnées et des dictionnaires de données | C | 6 |
| 7 | Cadres et dimensions de la qualité des données | D | 7 |
| 8 | Validation et profilage automatisés des données en Python et R | D | 8 |
| 9 | Concevoir un pipeline d'intégration de données reproductible | E | 9 (partie 1) |
| 10 | Gouvernance, responsabilité et durabilité des pipelines d'intégration de données | E | 9 (partie 2) |

**Parcours 2 : visualisation, hubs analytiques et IA responsable**

| # | Module | Unité | Semaine |
|---|---|---|---|
| 1 | Grammaire visuelle et choix du graphique | A | 1 |
| 2 | Graphiques statiques en Python et R | A | 2 |
| 3 | Visualisation interactive | B | 3 |
| 4 | Analyse géospatiale et cartographie sur les P-codes | B | 4 |
| 5 | Fondations des tableaux de bord | C | 5 |
| 6 | Schéma d'analyse assistée par l'IA | C | 6 |
| 7 | Prévision de séries temporelles régionales | D | 7 |
| 8 | Premiers modèles interprétables | D | 7 |
| 9 | Cadres de l'ONU et de l'UNESCO pour une IA responsable et évaluation d'impact éthique | E | 8 |
| 10 | Audit des biais, de l'équité et de la durabilité | E | 8 |

Chaque carnet comprend ses propres objectifs d'apprentissage, un exercice « À vous de jouer »
correspondant au site du cours et, lorsque le module le demande, un rappel d'IA responsable ou de
gouvernance. Dans chaque parcours, deux modules reposent sur des modèles de documents et la discussion
plutôt que sur le code (parcours 1 : modules 3, 5, 7 et 10 ; parcours 2 : modules 1 et 9), comme sur le
site du cours. Le chapitre 4 du site, dans chaque parcours, liste chaque module avec un lien « Run it »
vers sa paire de carnets.

## Documents Word

Chaque parcours dispose aussi d'un document de programme Word autonome (le livrable d'origine, de type
référentiel de compétences), généré séparément et ne faisant pas partie de cet historique git ; voir
les deux fichiers `.docx` fournis avec ce dépôt, ou régénérez-les à partir de `build.js` (parcours 2)
et `build1.js` (parcours 1) si le paquet npm `docx` est installé.

## Tout régénérer

L'arborescence `notebooks/` de chaque parcours est générée à partir de sources, de sorte qu'une
correction de formulation ou un nouveau module n'oblige pas à modifier directement des fichiers JSON :

```bash
python3 generate_repo.py                 # réécrit les 20 carnets du parcours 2 à partir de la liste MODULES
python3 generate_track1_notebooks.py     # réécrit les 20 carnets du parcours 1 à partir de la liste MODULES
python3 data/make_sample_data.py         # reconstruit les données d'exemple de la voie rapide si leur forme a changé
python3 data/make_track1_sources.py      # reconstruit les sources brutes du parcours 1 si leur forme a changé
python3 build_fr_notebooks.py            # reconstruit notebooks-fr/ à partir de notebooks/ et de i18n/notebooks_fr.json
python3 build_i18n.py                    # réinjecte i18n/fr_site.json dans docs/index.html
```

Réexécutez les carnets Python après la régénération :

```bash
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=track2 \
  notebooks/module-*/python.ipynb notebooks/track1/module-*/python.ipynb
python3 build_fr_notebooks.py            # puis recopiez les sorties dans notebooks-fr/
```

Si vous modifiez le contenu des modules dans `docs/index.html`, gardez les champs `num` des modules
dans ses tableaux `UNITS` (parcours 2) / `UNITS_T1` (parcours 1) synchronisés avec la liste `MODULES`
du script `generate_*.py` correspondant : les correspondances `SLUG_BY_NUM` / `SLUG_BY_NUM_T1` du site
reposent sur la même numérotation pour pointer vers le bon dossier de carnets.

## Licence

MIT, voir `LICENSE`.
