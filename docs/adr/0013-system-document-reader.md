# ADR-0013 — Un agent qui lit le document du système

**Date :** 2026-12-28 | **Statut :** Accepted

## Contexte

Mirador note la sévérité à partir d'une description de 2 000 caractères au plus. Les éléments qui
changent vraiment la note (qui valide un remboursement, quels droits porte un compte) sont
ailleurs, dans un document d'architecture. L'utilisateur peut maintenant déposer ce document.

## Décision

**Un agent séparé, après le Critic.** Le `Reader` reprend chaque menace retenue et la confronte au
document. Il choisit ses recherches, les reformule si les passages ne répondent pas, puis conclut.
Trois tours de recherche au plus.

**Il cherche aussi ce que l'analyse a manqué.** Pour chaque catégorie OWASP qu'aucune menace ne
couvre, il regarde si le document montre une faiblesse. Elle devient une menace seulement avec une
citation vérifiée. Ajouté le 30 décembre : la première analyse réelle avait manqué des réponses
affichées en HTML brut, pourtant écrites dans le document.

**Le modèle propose, le code décide.** Une citation ne compte que si elle figure mot pour mot dans
le passage. La sévérité ne bouge que si une citation vérifiée va dans ce sens, et d'un niveau au
plus. Sans citation, le rapport dit « non documenté » et garde la note.
La citation affichée vient du document, complétée jusqu'à la fin de la phrase. Un point annoncé
comme absent est d'abord cherché dans le document.

**Recherche hybride dans Postgres.** Vecteurs et mots exacts, fusionnés par rang. Pas de nouvelle
base : pgvector est déjà là, et un document tient en quelques centaines de passages.

**Des tables à part.** `system_documents` ne se mélange pas aux motifs ATLAS/OWASP. Le document
décrit un système, il n'est pas une source sur les menaces. Il est inutilisable après 24 heures,
et effacé de la base au dépôt suivant.

## Protection contre un document piégé

Un document est un texte non fiable : il peut contenir un ordre adressé au modèle.

1. Les passages qui ressemblent à un ordre sont écartés de la recherche et montrés à l'utilisateur.
2. Le Reader est le seul agent qui voit le document, et chercher dedans est son seul outil.
3. Les passages sont entourés d'une marque tirée au hasard et présentés comme des données.
4. Quoi que dise le document, la note baisse d'un niveau au plus, avec la citation affichée. Il peut
   ajouter une fausse menace, mais jamais en retirer une.
5. Le PDF est lu dans un processus séparé, sans les secrets, avec une limite de temps.

## Mesure

Sur 22 menaces et trois systèmes fictifs, le document fait passer les gravités justes de 50 % à
80 %. Une recherche unique fait 89 %, avec un appel de moins par menace : sur des documents de 8 ou 9
passages, elle lit presque tout. **L'intérêt des recherches répétées n'est donc pas démontré.** On
garde la boucle pour les documents longs, à mesurer. Si elle n'y apporte rien, une recherche
unique la remplacera. Détails dans [EVAL_READER](../EVAL_READER.md).

## Limites

- Le premier filtre repose sur des expressions, en français et en anglais. Une phrase tournée
  autrement passe. L'évaluation contient un piège écrit pour cela.
- Un texte invisible dans un PDF (blanc sur blanc) est lu comme le reste, sans être signalé.
- Le document est cru sur parole : Mirador ne vérifie pas que la mesure décrite existe.
- La recherche de menaces oubliées ne porte que sur les catégories OWASP sans menace, et en ajoute
  une au plus par catégorie. Une faille secondaire dans une catégorie déjà couverte peut manquer :
  sur un essai réel, des données jamais effacées de l'index vectoriel n'ont pas été relevées.
- Deux analyses du même document ne donnent pas la même liste. Sur l'essai réel, des journaux que
  personne ne relit ont été relevés une fois sur deux.
- Une menace trouvée est fondue dans une autre quand elles partagent l'essentiel de leurs citations.
- Les PDF scannés sont refusés, faute de reconnaissance de caractères.
- Les citations restent dans le rapport après l'effacement du document.
- L'API n'a pas de connexion propre : l'accès est protégé par le frontend (ADR-0012).

## Alternatives écartées

- **Tout le document dans le prompt.** Simple, et valable pour deux pages. Mais le coût se paie à
  chaque menace et l'ordre caché atteint le modèle à coup sûr.
- **Une seule recherche par menace.** C'est le RAG habituel, gardé comme point de comparaison dans
  `scripts/eval_reader.py`.
- **Donner le document à l'Analyst.** Un ordre caché aurait alors pu effacer des menaces.
