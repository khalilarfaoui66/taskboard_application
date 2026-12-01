# TaskBoard — Kanban d'équipe pour étudiants

Application web de suivi de tâches (À faire → En cours → Terminé) avec priorités, dates limites,
alerte de retard et barre de progression.

## Architecture (MVC)
| Couche | Fichier |
|---|---|
| Modèle | `models.py` (SQLite) |
| Vue | `templates/` (Jinja + Bootstrap) |
| Contrôleur | `app.py` (Flask) |

## Installation et lancement
```bash
pip install -r requirements.txt
python app.py
```
Puis ouvrir http://127.0.0.1:5000

## Tests
```bash
python -m pytest tests -v
```

## Fonctionnalités
- Créer, modifier, supprimer une tâche
- Déplacer une tâche entre colonnes
- Priorité (Haute / Moyenne / Basse) et personne assignée
- Date limite avec alerte « EN RETARD »
- Progression globale en %
