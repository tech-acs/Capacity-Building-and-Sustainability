# Données

[English](README.md) · **Français**

Chaque carnet de ce dépôt fonctionne par défaut avec des données **synthétiques** : une nouvelle copie
marche sans téléchargement, sans inscription et sans attendre une demande de données. Il y a deux
façons de les obtenir, et elles concordent sur chaque nombre parce que les deux partent de la même
source initialisée (`_rwanda_synth.py`).

**Voie rapide (directement vers le jeu de données traité) :** pour suivre le parcours 2 sans avoir
d'abord fait le parcours 1 :

```bash
python3 data/make_sample_data.py
```

**Voie lente (la plus réaliste) :** trois sources brutes désordonnées rapprochées par un véritable
pipeline d'intégration du parcours 1 (carnets `notebooks/track1/module-01...` jusqu'à `module-09...`),
ce qui ressemble aux données réelles de la Commission économique pour l'Afrique avant qu'elles ne soient utilisables :

```bash
python3 data/make_track1_sources.py
# puis suivre les carnets du parcours 1 dans l'ordre ; le module 9 publie
# lui-même data/processed/track2_dataset.csv à partir de ces fichiers bruts
```

L'une ou l'autre voie écrit :

- `data/raw/synthetic_eicv_extract.csv` : un extrait fabriqué, calqué sur une enquête auprès des
  ménages : 10 vrais districts du Rwanda (répartis sur les 5 provinces), 24 mois, une valeur `value`
  de type bien-être et des colonnes `feature_1`/`feature_2`/`outcome` pour les exercices de
  modélisation de l'unité D. (Voie rapide uniquement.)
- `data/raw/partner_a_finance_export.csv`, `partner_b_survey_export.csv`,
  `partner_c_hdx_pull.csv`, `cod_ab_gazetteer.csv` : les mêmes valeurs sous-jacentes, réparties en
  trois exports de forme inconsistante, plus le répertoire de P-codes qui les rapproche, à intégrer
  dans le parcours 1. Deux lignes comportent volontairement un nom de district mal orthographié, pour
  que le module 4 du parcours 1 ait quelque chose de réel à détecter. (Voie lente uniquement.)
- `data/processed/track2_dataset.csv` : le jeu de données que lit chaque carnet du parcours 2. Produit
  directement par la voie rapide, ou publié par le pipeline du module 9 du parcours 1 à partir des
  sources brutes ci-dessus ; numériquement identique dans les deux cas.
- `data/processed/admin_boundaries_synthetic.geojson` : un rectangle par district, à peu près au bon
  endroit du pays, pour les exercices de jointure et de cartographie du module 4. (Voie rapide
  uniquement ; le parcours 1 ne régénère pas ce fichier pour le moment.)

**Aucun de ces nombres n'est réel**, et les valeurs `district_pcode` portent un préfixe manifestement
faux, `SIM-`, précisément pour qu'on ne puisse jamais les confondre avec un véritable `ADM2_PCODE` de
HDX. Les noms de provinces et de districts sont de la vraie géographie du Rwanda (c'est un simple fait,
pas une statistique) ; tout ce qui est numérique est une sortie de `numpy.random`.

## Données des exercices d'IA augmentée

Les encadrés « Volet IA augmentée » du site du cours utilisent un second ensemble indépendant de
fichiers **synthétiques**. Ils ont leur propre générateur initialisé, de sorte qu'ils ne modifient
jamais le passage de relais du parcours 1 au parcours 2 décrit ci-dessus :

```bash
python3 data/make_ai_workshop_data.py     # (re)construit tous les fichiers ci-dessous, de façon déterministe
python3 build_site_figures.py             # (re)construit les graphiques du site à partir d'eux et les injecte dans docs/index.html
```

| Fichier | Utilisé dans | Ce que c'est |
|---|---|---|
| `data/raw/messy_nso_workbook.xlsx` | Parcours 1, module 4 | Classeur Excel de type institut national de statistique, à trois feuilles, avec des problèmes plantés exprès (libellés de période sous quatre graphies, valeurs manquantes codées en texte, variantes de casse et d'espaces, nombres en texte `"9.0%"`, quatre formats de date, doublons, une ligne vide, lignes de titre) |
| `data/processed/messy_workbook_ground_truth.csv` | Parcours 1, module 4 | La bonne réponse propre (52 lignes), pour vérifier un script de nettoyage |
| `data/processed/messy_workbook_planted_issues.csv` | Parcours 1, module 4 | Ce qui a été abîmé et combien de fois (60 problèmes plantés) |
| `data/processed/national_indicators.csv` | Parcours 2, modules 5, 7, 8 | Trimestriel 2012T1-2025T4 : croissance du PIB, chômage, inflation, croissance des exportations, scolarisation, avec un choc planté en 2020 |
| `data/processed/regional_indicators.csv` | Parcours 1, module 8 | Annuel 2015-2024 x 10 districts, avec 3 anomalies plantées signalées dans `planted_anomaly` |
| `data/processed/gdp_regression_results.csv` | Parcours 2, module 8 | Un tableau de régression (écrit par `build_site_figures.py`) pour l'exercice de note d'orientation |

**Ces données sont fabriquées, ce ne sont pas des statistiques.** Ne les citez pas. Pour utiliser des
séries réelles à la place, `python3 data/fetch_world_bank.py` télécharge les séries annuelles de
croissance du PIB et de chômage du Rwanda depuis l'API des indicateurs de la Banque mondiale vers
`data/processed/national_indicators_worldbank.csv` (nécessite internet ; le script s'arrête sans rien
modifier si l'API est inaccessible). Il n'a pas été exécuté sur l'API réelle lors de la construction de
ce matériel : testez-le une fois avant un atelier. Les séries réelles étant annuelles, remplacez
`frequency = 4` et les hypothèses trimestrielles par des hypothèses annuelles dans le carnet de
prévision.

Dépendances pour ces nouveaux fichiers : `openpyxl` (Python) / `readxl` (R) pour le classeur.

## Utiliser de vraies données

Lorsque vous êtes prêt à travailler sur les vraies données, voir le chapitre 3 du site du cours pour la
liste complète des sources et les notes d'accès. Le chemin le plus court :

1. **Données tabulaires** : récupérez un extrait du [Catalogue central de données du
   NISR](https://microdata.statistics.gov.rw/) (EICV, enquête sur la main-d'œuvre ou indicateurs du
   recensement), enregistrez-le dans `data/raw/` et relancez la cellule de chargement et de nettoyage
   du carnet du module 1 sur ce fichier au lieu de `synthetic_eicv_extract.csv`. Renommez ses colonnes
   pour qu'elles correspondent au schéma ci-dessus (`date`, `province`, `district`, `district_pcode`,
   `value`, ...) : les noms exacts de colonnes d'un extrait réel dépendent du dictionnaire de codes
   propre au cycle d'enquête, cette étape de renommage est donc prévue, ce n'est pas un bogue.
2. **Limites** : téléchargez les véritables limites administratives du Rwanda (COD-AB) depuis
   [HDX](https://data.humdata.org/dataset/cod-ab-rwa), enregistrez le GeoJSON ou le shapefile dans
   `data/raw/` et joignez sur la vraie colonne `ADM2_PCODE` au lieu du `pcode_sim` de ce dépôt.
3. Tous les carnets, à partir de là, restent inchangés : la clé de jointure, les noms de colonnes et le
   code des graphiques sont écrits en fonction du schéma, et non de la source précise (synthétique).

Pour les autres pays africains, les autres instituts nationaux de statistique, WorldPop, la Banque
mondiale, l'Afrobaromètre et un guide du moissonnage web responsable en dernier recours, voir le
chapitre 3 du site du cours dans son intégralité.
