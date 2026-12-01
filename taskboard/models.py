"""Modèle (M du MVC) : accès à la base SQLite et opérations sur la table `task`."""
import sqlite3
from datetime import date

STATUTS = ["À faire", "En cours", "Terminé"]
PRIORITES = ["Haute", "Moyenne", "Basse"]


def get_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    """Crée la table si elle n'existe pas."""
    conn = get_db(db_path)
    with conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS task (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                description TEXT DEFAULT '',
                statut TEXT NOT NULL DEFAULT 'À faire',
                priorite TEXT NOT NULL DEFAULT 'Moyenne',
                date_limite TEXT,
                assigne_a TEXT DEFAULT ''
            )"""
        )
    conn.close()


def _executer(db_path, sql, params=()):
    conn = get_db(db_path)
    try:
        with conn:
            cur = conn.execute(sql, params)
            return cur.lastrowid
    finally:
        conn.close()


def lister_taches(db_path):
    conn = get_db(db_path)
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM task ORDER BY id DESC")]
    finally:
        conn.close()


def obtenir_tache(db_path, task_id):
    conn = get_db(db_path)
    try:
        row = conn.execute("SELECT * FROM task WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def ajouter_tache(db_path, titre, description="", priorite="Moyenne", date_limite=None, assigne_a=""):
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    if priorite not in PRIORITES:
        raise ValueError("Priorité invalide")
    return _executer(
        db_path,
        "INSERT INTO task (titre, description, priorite, date_limite, assigne_a) VALUES (?,?,?,?,?)",
        (titre.strip(), description, priorite, date_limite or None, assigne_a),
    )


def modifier_tache(db_path, task_id, titre, description, priorite, date_limite, assigne_a):
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    _executer(
        db_path,
        "UPDATE task SET titre=?, description=?, priorite=?, date_limite=?, assigne_a=? WHERE id=?",
        (titre.strip(), description, priorite, date_limite or None, assigne_a, task_id),
    )


def changer_statut(db_path, task_id, statut):
    if statut not in STATUTS:
        raise ValueError("Statut invalide")
    _executer(db_path, "UPDATE task SET statut=? WHERE id=?", (statut, task_id))


def supprimer_tache(db_path, task_id):
    _executer(db_path, "DELETE FROM task WHERE id=?", (task_id,))


def progression(taches):
    """Pourcentage de tâches terminées (0 si aucune tâche)."""
    if not taches:
        return 0
    terminees = sum(1 for t in taches if t["statut"] == "Terminé")
    return round(100 * terminees / len(taches))


def statistiques(taches):
    """Compte les tâches par statut, par priorité, par personne et en retard."""
    stats = {
        "total": len(taches),
        "par_statut": {s: 0 for s in STATUTS},
        "par_priorite": {p: 0 for p in PRIORITES},
        "par_personne": {},
        "en_retard": 0,
        "progression": progression(taches),
    }
    for t in taches:
        stats["par_statut"][t["statut"]] += 1
        stats["par_priorite"][t["priorite"]] += 1
        nom = t["assigne_a"] or "Non assignée"
        stats["par_personne"][nom] = stats["par_personne"].get(nom, 0) + 1
        if est_en_retard(t):
            stats["en_retard"] += 1
    return stats


def est_en_retard(tache, aujourdhui=None):
    """Vrai si la date limite est dépassée et la tâche non terminée."""
    if not tache.get("date_limite") or tache["statut"] == "Terminé":
        return False
    aujourdhui = aujourdhui or date.today().isoformat()
    return tache["date_limite"] < aujourdhui
