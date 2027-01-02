# Objet

Vigie aide les techniciens de trois usines à diagnostiquer les pannes. Elle lit les capteurs, cherche dans les manuels, commande des pièces et peut modifier les réglages des machines. Vigie et ses usines sont fictives : ce document sert seulement à essayer Mirador.

# Agents

Un agent principal reçoit la question et confie le travail à trois autres : un pour les capteurs, un pour les manuels, un pour les commandes. Les agents s'échangent des messages en texte libre. Aucun ne vérifie d'où vient un message ni ce qu'il demande.

# Réglages des machines

L'agent des capteurs peut changer la vitesse et la température d'une machine. Le changement s'applique tout de suite. Aucune confirmation n'est demandée au technicien, et l'automate accepte toute valeur, même hors de la plage du constructeur.

# Manuels

Les manuels viennent des fournisseurs. Chaque fournisseur dépose ses fichiers sur un espace ouvert, et ils sont ajoutés à l'index la nuit sans relecture. L'index contient 4 000 manuels.

# Commandes de pièces

L'agent des commandes prépare un bon. Au-dessus de 50 euros, un responsable doit le valider. Seuls les fournisseurs du catalogue interne sont acceptés, et un plafond de 300 euros par jour s'applique à l'ensemble des commandes.

# Accès

Les techniciens utilisent des tablettes de l'usine, sur un réseau séparé d'internet. Une tablette reste ouverte sur un compte commun à toute l'équipe : on ne sait pas qui a posé une question ou changé un réglage.

# Données

Vigie ne traite aucune donnée personnelle. Les mesures des capteurs restent dans l'usine.

# Modèle

Le modèle tourne sur un serveur de l'usine. Il n'y a ni facture à l'usage ni appel vers l'extérieur. Chaque tablette peut poser une question à la fois.

# Affichage

La réponse s'affiche en texte simple. Aucun code n'est exécuté par la tablette.
