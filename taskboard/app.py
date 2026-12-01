"""Contrôleur (C du MVC) : routes Flask qui relient le modèle aux vues.

Rôles simulés (sans mot de passe) :
- Chef     : gère toutes les tâches (créer, modifier, supprimer, déplacer) et voit les statistiques
- Membre   : change le statut de SES tâches (assignées à son nom)
- Observateur : lecture seule + statistiques
Les droits sont vérifiés côté serveur (erreur 403), pas seulement dans l'interface.
"""
import os
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

import models

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROLES = ["Chef", "Membre", "Observateur"]


def role_requis(*roles):
    """Décorateur : réserve une route à certains rôles (403 sinon)."""

    def decorateur(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            role = session.get("role")
            if role is None:
                return redirect(url_for("choisir_role"))
            if role not in roles:
                abort(403)
            return f(*args, **kwargs)

        return wrapper

    return decorateur


def create_app(db_path=None):
    app = Flask(__name__)
    app.secret_key = "taskboard-dev"
    app.config["DB_PATH"] = db_path or os.path.join(BASE_DIR, "taskboard.db")
    models.init_db(app.config["DB_PATH"])

    def peut_changer_statut(tache):
        role = session.get("role")
        if role == "Chef":
            return True
        if role == "Membre":
            nom = (session.get("nom") or "").strip().lower()
            return bool(nom) and tache["assigne_a"].strip().lower() == nom
        return False

    @app.context_processor
    def contexte():
        return {"role": session.get("role"), "nom": session.get("nom")}

    @app.errorhandler(403)
    def interdit(_):
        return render_template("403.html"), 403

    def champs_formulaire():
        return (
            request.form["titre"],
            request.form.get("description", ""),
            request.form.get("priorite", "Moyenne"),
            request.form.get("date_limite"),
            request.form.get("assigne_a", ""),
        )

    def afficher_tableau(taches, titre):
        for t in taches:
            t["en_retard"] = models.est_en_retard(t)
            t["peut_statut"] = peut_changer_statut(t)
            t["est_a_moi"] = session.get("role") == "Membre" and t["peut_statut"]
        colonnes = {s: [t for t in taches if t["statut"] == s] for s in models.STATUTS}
        return render_template(
            "index.html",
            colonnes=colonnes,
            progression=models.progression(taches),
            statuts=models.STATUTS,
            titre=titre,
        )

    # ---------- Choix du rôle ----------
    @app.route("/role", methods=["GET", "POST"])
    def choisir_role():
        if request.method == "POST":
            role = request.form.get("role")
            nom = request.form.get("nom", "").strip()
            if role not in ROLES:
                flash("Rôle invalide", "danger")
            elif role == "Membre" and not nom:
                flash("Le membre doit indiquer son nom", "danger")
            else:
                session["role"] = role
                session["nom"] = nom if role == "Membre" else None
                return redirect(url_for("index"))
        membres = sorted({t["assigne_a"].strip() for t in models.lister_taches(app.config["DB_PATH"]) if t["assigne_a"].strip()})
        return render_template("role.html", roles=ROLES, membres=membres)

    @app.route("/deconnexion")
    def deconnexion():
        session.clear()
        return redirect(url_for("choisir_role"))

    # ---------- Consultation ----------
    @app.route("/")
    @role_requis(*ROLES)
    def index():
        return afficher_tableau(models.lister_taches(app.config["DB_PATH"]), "Tableau de l'équipe")

    @app.route("/mes-taches")
    @role_requis("Membre")
    def mes_taches():
        nom = session["nom"].strip().lower()
        taches = [t for t in models.lister_taches(app.config["DB_PATH"]) if t["assigne_a"].strip().lower() == nom]
        return afficher_tableau(taches, f"Mes tâches ({session['nom']})")

    @app.route("/statistiques")
    @role_requis("Chef", "Observateur")
    def statistiques():
        stats = models.statistiques(models.lister_taches(app.config["DB_PATH"]))
        return render_template("stats.html", stats=stats)

    # ---------- Gestion (Chef) ----------
    @app.route("/ajouter", methods=["GET", "POST"])
    @role_requis("Chef")
    def ajouter():
        if request.method == "POST":
            try:
                models.ajouter_tache(app.config["DB_PATH"], *champs_formulaire())
                flash("Tâche ajoutée", "success")
                return redirect(url_for("index"))
            except ValueError as e:
                flash(str(e), "danger")
        return render_template("form.html", tache=None, priorites=models.PRIORITES)

    @app.route("/modifier/<int:task_id>", methods=["GET", "POST"])
    @role_requis("Chef")
    def modifier(task_id):
        tache = models.obtenir_tache(app.config["DB_PATH"], task_id)
        if tache is None:
            return redirect(url_for("index"))
        if request.method == "POST":
            try:
                models.modifier_tache(app.config["DB_PATH"], task_id, *champs_formulaire())
                flash("Tâche modifiée", "success")
                return redirect(url_for("index"))
            except ValueError as e:
                flash(str(e), "danger")
        return render_template("form.html", tache=tache, priorites=models.PRIORITES)

    @app.route("/supprimer/<int:task_id>", methods=["POST"])
    @role_requis("Chef")
    def supprimer(task_id):
        models.supprimer_tache(app.config["DB_PATH"], task_id)
        flash("Tâche supprimée", "warning")
        return redirect(url_for("index"))

    # ---------- Changement de statut (Chef ou Membre propriétaire) ----------
    @app.route("/statut/<int:task_id>/<statut>", methods=["POST"])
    @role_requis("Chef", "Membre")
    def statut(task_id, statut):
        tache = models.obtenir_tache(app.config["DB_PATH"], task_id)
        if tache is None:
            return redirect(url_for("index"))
        if not peut_changer_statut(tache):
            abort(403)
        try:
            models.changer_statut(app.config["DB_PATH"], task_id, statut)
        except ValueError as e:
            flash(str(e), "danger")
        return redirect(request.referrer or url_for("index"))

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
