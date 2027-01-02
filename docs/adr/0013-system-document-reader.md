# ADR-0013 — Un agent qui lit le document du système

**Date :** 2026-12-28 | **Statut :** Accepted

## Contexte

Mirador note la sévérité à partir d'une description de 2 000 caractères au plus. Les éléments qui
changent vraiment la note (qui valide un remboursement, quels droits porte un compte) sont
ailleurs, dans un document d'architecture. L'utilisateur peut maintenant déposer ce document.

## Décision

**Un agent séparé, après le Critic.** Le `Reader` reprend chaque menace retenue et la confronte au
document. Le code fait une recherche avec le texte de la menace, l'agent lit les 8 passages trouvés
et conclut.

**Une seule recherche, et non une boucle.** La première version laissait l'agent choisir ses
recherches et recommencer, trois tours au plus. Deux mesures l'ont écartée le 30 décembre (voir
plus bas). Le code sait encore le faire (`max_search_rounds`), mais le réglage par défaut est un.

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
80 % avec l'agent qui choisit ses recherches, et à 89 % avec une recherche unique. Ces documents ne
font que 8 ou 9 passages, donc une recherche y lit presque tout ([EVAL_READER](../EVAL_READER.md)).

D'où un second test, sur un document de 77 passages où l'exception est écrite loin de la règle. La
règle de décision a été fixée avant : l'agent restait s'il citait la bonne section au moins 10 points
plus souvent. Il la cite dans 56 % des cas dispersés, contre 89 % pour une recherche unique. Il
s'arrêtait dès qu'il avait trouvé la règle générale, sans chercher l'exception
([EVAL_LONG_DOCUMENT](../EVAL_LONG_DOCUMENT.md)).

## Ajout du 31 décembre 2026 : corriger la menace avant de la noter

Sur un rapport réel, une menace écrite avant la lecture du document parlait d'une API « sans
authentification ni limite ». Le document disait le contraire, le Reader citait même la limite de 60
requêtes par heure, et la gravité montait quand même. Le modèle suivait le texte de la menace.

Un appel séparé cherche donc d'abord ce que le document contredit, et réécrit la menace. Il faut une
citation vérifiée, l'ancien texte reste visible dans le rapport, et une menace que le document limite
ainsi ne peut plus monter. Cela coûte un appel au modèle par menace. L'effet sur l'évaluation publiée
n'est pas encore mesuré.

## Ajout du 2 janvier 2027 : ce qu'un deuxième rapport réel a montré

- **Deux vérifications perdues.** Le modèle a refusé deux fois l'étape facultative qui relit la liste
  des points manquants (erreur 400 sans raison), et toute la vérification était abandonnée. Une étape
  facultative ne peut plus faire échouer le reste, et le second essai change la demande.
- **Des bibliothèques supposées.** Un nom de produit que ni l'utilisateur ni le document ne donne est
  retiré de la menace, avec ses CVE. C'est la seule correction sans citation : le code vérifie que le
  nom est absent des deux textes et de la nouvelle version.
- **Une fausse découverte.** Le Reader avait pris une phrase du document pour une fuite vers les
  attaquants. Une seconde lecture, qui ne voit que les citations, doit maintenant confirmer. Elle peut
  aussi écarter une vraie faiblesse : ce n'est pas encore mesuré.
- **Un tour de recherche moins bon que le précédent** remplaçait ses menaces. Le Critic garde le
  meilleur des deux.

## Limites

- Le premier filtre repose sur des expressions, en français et en anglais. Une phrase tournée
  autrement passe. L'évaluation contient un piège écrit pour cela.
- Un texte invisible dans un PDF (blanc sur blanc) est lu comme le reste, sans être signalé.
- Le document est cru sur parole : Mirador ne vérifie pas que la mesure décrite existe.
- La recherche de menaces oubliées ne porte que sur les catégories OWASP sans menace, et en ajoute
  une au plus par catégorie. Une faille secondaire dans une catégorie déjà couverte peut manquer :
  sur un essai réel, des données jamais effacées de l'index vectoriel n'ont pas été relevées.
- Une exception qui contredit une règle peut être citée sans que la gravité suive. Un document plus
  long que 77 passages n'a pas été testé.
- Deux analyses du même document ne donnent pas la même liste. Sur l'essai réel, des journaux que
  personne ne relit ont été relevés une fois sur deux.
- Une menace trouvée est fondue dans une autre quand elles partagent l'essentiel de leurs citations.
- Les PDF scannés sont refusés, faute de reconnaissance de caractères.
- Les citations restent dans le rapport après l'effacement du document.
- L'API n'a pas de connexion propre : l'accès est protégé par le frontend (ADR-0012).

## Alternatives écartées

- **Tout le document dans le prompt.** Simple, et valable pour deux pages. Mais le coût se paie à
  chaque menace et l'ordre caché atteint le modèle à coup sûr.
- **Un agent qui choisit toutes ses recherches.** Essayé, mesuré, moins bon (voir Mesure).
- **Donner le document à l'Analyst.** Un ordre caché aurait alors pu effacer des menaces.
