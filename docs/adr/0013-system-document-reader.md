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

**Il cherche aussi ce que l'analyse a manqué** (remplacé, voir la révision). Pour chaque catégorie OWASP qu'aucune menace ne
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

## Révision du 2 janvier 2027 : partir du document

Deux rapports réels ont montré des menaces inventées, répétées ou contraires au document. Corriger
ces menaces une par une ajoutait des règles taillées pour un seul document. La cause était plus
haut : les menaces étaient écrites avant la lecture, une par domaine de recherche. Relues à la main,
25 sur 44 ne reposaient sur aucune faiblesse écrite.

Les méthodes établies décrivent d'abord le système. C'est maintenant l'ordre suivi :

1. le **Mapper** cite les faits utiles, et le code vérifie chaque citation ;
2. le **Modeler** écrit les menaces à partir de ces faits, puis relit toute la liste. Une menace ne
   reste que si la relecture nomme le fait qui montre la faiblesse ;
3. le **Critic** mesure la part des manques du document qu'une menace utilise. Compter les catégories
   OWASP demandait des menaces que le système n'a pas ;
4. le **Reader** ne fait plus que vérifier la gravité. Sa recherche par catégorie est supprimée.

Un rapport peut être vide. Sans document, rien ne change.

**Mesure**, sur trois documents gardés de côté et passés une seule fois
([EVAL_REPORT](../EVAL_REPORT.md)) : 100 % des faiblesses connues trouvées contre 89 %, et 65 % des
menaces liées à une vraie faiblesse contre 44 %, pour trois fois moins de tokens.

**Ce que l'on perd.** Les points 2 et 4 de la protection ci-dessus ne valent plus que pour la
gravité. Le document atteint maintenant d'autres agents, sous forme de citations présentées comme des
données, et un texte piégé qui passe le premier filtre pourrait faire retirer une menace. Le rapport
liste les manques qu'aucune menace n'utilise, ce qui peut le révéler. Ce risque n'est pas mesuré.

## Limites

- Le premier filtre repose sur des expressions, en français et en anglais. Une phrase tournée
  autrement passe. L'évaluation contient un piège écrit pour cela.
- Un texte invisible dans un PDF (blanc sur blanc) est lu comme le reste, sans être signalé.
- Le document est cru sur parole : Mirador ne vérifie pas que la mesure décrite existe.
- Un système bien protégé reçoit encore quelques menaces peu fondées, et environ une menace sur
  quatre contient un énoncé que le document contredit.
- Une exception qui contredit une règle peut être citée sans que la gravité suive. Un document plus
  long que 77 passages n'a pas été testé.
- Deux analyses du même document ne donnent pas la même liste. Sur l'essai réel, des journaux que
  personne ne relit ont été relevés une fois sur deux.
- Les PDF scannés sont refusés, faute de reconnaissance de caractères.
- Les citations restent dans le rapport après l'effacement du document.
- L'API n'a pas de connexion propre : l'accès est protégé par le frontend (ADR-0012).

## Alternatives écartées

- **Tout le document dans le prompt.** Simple, et valable pour deux pages. Mais le coût se paie à
  chaque menace et l'ordre caché atteint le modèle à coup sûr.
- **Un agent qui choisit toutes ses recherches.** Essayé, mesuré, moins bon (voir Mesure).
- **Donner le document à l'Analyst.** Écarté en décembre à cause des ordres cachés, puis retenu en
  janvier sous forme de faits cités : sans cela, les menaces étaient écrites à l'aveugle.
