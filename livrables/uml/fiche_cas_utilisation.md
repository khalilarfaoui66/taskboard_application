# Description textuelle des cas d'utilisation détaillés — TaskBoard

Ces fiches complètent le diagramme de cas d'utilisation détaillé (`cas_utilisation_detaille.png`).
Elles décrivent le comportement réel de l'application (fichiers `app.py` et `models.py`).

---

## Fiche 1 — Changer le statut d'une tâche

| Élément | Description |
|---|---|
| **Nom** | Changer le statut d'une tâche |
| **Acteurs** | Chef d'équipe, Membre |
| **Objectif** | Faire avancer une tâche entre les colonnes « À faire », « En cours » et « Terminé ». |
| **Préconditions** | L'utilisateur a choisi son rôle (Chef, ou Membre avec son nom). La tâche existe. |
| **Postconditions** | Le nouveau statut est enregistré dans la base ; la tâche s'affiche dans la nouvelle colonne et la progression est recalculée. |
| **Cas inclus** | Vérifier le rôle |
| **Extension** | Refuser l'accès (erreur 403) |

### Scénario nominal (un Membre déplace sa propre tâche)
1. Le Membre consulte le tableau de l'équipe ou la page « Mes tâches ».
2. Le système affiche les boutons de déplacement uniquement sur les tâches qui lui sont assignées.
3. Le Membre clique sur un bouton, par exemple « → Terminé ».
4. Le système vérifie que l'utilisateur a le rôle Chef ou Membre.
5. Le système récupère la tâche dans la base.
6. Le système vérifie que la tâche est assignée au nom du Membre (sans tenir compte des majuscules).
7. Le système enregistre le nouveau statut.
8. Le système réaffiche la page précédente : la tâche apparaît dans la colonne « Terminé ».

### Scénarios alternatifs
- **A1 — Le Chef déplace une tâche.** À l'étape 6, la vérification est toujours acceptée : le Chef peut déplacer n'importe quelle tâche. Le scénario reprend à l'étape 7.
- **A2 — La tâche n'existe pas** (par exemple, supprimée entre-temps). À l'étape 5, le système ne trouve pas la tâche et renvoie l'utilisateur vers le tableau, sans modification.
- **A3 — Statut invalide.** À l'étape 7, si le statut demandé ne fait pas partie des trois statuts autorisés, le système affiche le message « Statut invalide » et ne modifie rien.

### Scénarios d'erreur
- **E1 — La tâche appartient à un autre membre.** À l'étape 6, la vérification échoue : le système affiche la page « Accès refusé (403) » et le statut n'est pas modifié.
- **E2 — L'utilisateur est Observateur.** À l'étape 4, le rôle n'est pas autorisé : le système affiche la page « Accès refusé (403) ».
- **E3 — Aucun rôle choisi.** À l'étape 4, le système redirige l'utilisateur vers la page de choix du rôle.

> Remarque : les droits sont vérifiés par le serveur. Même si un utilisateur envoie la requête directement (sans passer par un bouton), un Membre ne peut pas modifier la tâche d'un autre.

---

## Fiche 2 — Créer une tâche

| Élément | Description |
|---|---|
| **Nom** | Créer une tâche |
| **Acteur** | Chef d'équipe |
| **Objectif** | Ajouter une nouvelle tâche au tableau de l'équipe. |
| **Préconditions** | L'utilisateur a choisi le rôle Chef. |
| **Postconditions** | La tâche est enregistrée dans la base avec le statut « À faire » et apparaît dans la première colonne du tableau. |
| **Cas inclus** | Vérifier le rôle, Valider la saisie |
| **Extensions** | Afficher un message d'erreur, Refuser l'accès (erreur 403) |

### Scénario nominal
1. Le Chef clique sur « + Nouvelle tâche ».
2. Le système vérifie que l'utilisateur a le rôle Chef.
3. Le système affiche le formulaire : titre (obligatoire), description, priorité (Moyenne par défaut), date limite, personne assignée.
4. Le Chef remplit le formulaire et clique sur « Enregistrer ».
5. Le système vérifie que le titre n'est pas vide et que la priorité est Haute, Moyenne ou Basse.
6. Le système enregistre la tâche avec le statut « À faire ».
7. Le système affiche le tableau avec le message « Tâche ajoutée ».

### Scénarios alternatifs
- **A1 — Annulation.** À l'étape 4, le Chef clique sur « Annuler » : le système revient au tableau sans rien enregistrer.

### Scénarios d'erreur
- **E1 — Titre vide.** À l'étape 5, le système affiche le message « Le titre est obligatoire » et réaffiche le formulaire. Rien n'est enregistré.
- **E2 — Priorité invalide.** À l'étape 5, le système affiche « Priorité invalide ». Rien n'est enregistré.
- **E3 — L'utilisateur n'est pas Chef.** À l'étape 2, un Membre ou un Observateur reçoit la page « Accès refusé (403) ».
- **E4 — Aucun rôle choisi.** À l'étape 2, le système redirige vers la page de choix du rôle.
