import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import models
from app import create_app


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    models.init_db(path)
    return path


@pytest.fixture
def app_(db_path):
    app = create_app(db_path)
    app.config["TESTING"] = True
    return app


def client_role(app, role, nom=None):
    """Client de test déjà « connecté » avec un rôle simulé."""
    c = app.test_client()
    with c.session_transaction() as s:
        s["role"] = role
        s["nom"] = nom
    return c


# ---------- Tests unitaires (modèle) ----------
def test_ajouter_et_lister(db_path):
    models.ajouter_tache(db_path, "Écrire le rapport", priorite="Haute")
    taches = models.lister_taches(db_path)
    assert len(taches) == 1
    assert taches[0]["titre"] == "Écrire le rapport"
    assert taches[0]["statut"] == "À faire"


def test_titre_vide_refuse(db_path):
    with pytest.raises(ValueError):
        models.ajouter_tache(db_path, "   ")


def test_changer_statut(db_path):
    tid = models.ajouter_tache(db_path, "Coder")
    models.changer_statut(db_path, tid, "Terminé")
    assert models.obtenir_tache(db_path, tid)["statut"] == "Terminé"


def test_statut_invalide(db_path):
    tid = models.ajouter_tache(db_path, "Coder")
    with pytest.raises(ValueError):
        models.changer_statut(db_path, tid, "Inconnu")


def test_supprimer(db_path):
    tid = models.ajouter_tache(db_path, "Temp")
    models.supprimer_tache(db_path, tid)
    assert models.obtenir_tache(db_path, tid) is None


def test_progression():
    assert models.progression([]) == 0
    taches = [{"statut": "Terminé"}, {"statut": "À faire"}]
    assert models.progression(taches) == 50


def test_retard():
    t = {"statut": "À faire", "date_limite": "2020-01-01"}
    assert models.est_en_retard(t, "2026-12-01") is True
    t["statut"] = "Terminé"
    assert models.est_en_retard(t, "2026-12-01") is False


def test_statistiques_modele():
    taches = [
        {"statut": "Terminé", "priorite": "Haute", "assigne_a": "Ali", "date_limite": None},
        {"statut": "À faire", "priorite": "Basse", "assigne_a": "", "date_limite": "2020-01-01"},
    ]
    st = models.statistiques(taches)
    assert st["total"] == 2 and st["en_retard"] == 1 and st["progression"] == 50
    assert st["par_personne"]["Non assignée"] == 1


# ---------- Tests fonctionnels (routes) ----------
def test_sans_role_redirige_vers_choix(app_):
    r = app_.test_client().get("/")
    assert r.status_code == 302 and "/role" in r.headers["Location"]


def test_choix_role_membre_sans_nom_refuse(app_):
    r = app_.test_client().post("/role", data={"role": "Membre", "nom": ""})
    assert r.status_code == 200 and b"nom" in r.data


def test_chef_page_accueil(app_):
    r = client_role(app_, "Chef").get("/")
    assert r.status_code == 200 and b"TaskBoard" in r.data


def test_chef_ajoute_tache(app_):
    c = client_role(app_, "Chef")
    r = c.post("/ajouter", data={"titre": "Tester", "priorite": "Basse"}, follow_redirects=True)
    assert "Tester".encode() in r.data


def test_ajout_titre_vide(app_):
    r = client_role(app_, "Chef").post("/ajouter", data={"titre": "", "priorite": "Basse"})
    assert r.status_code == 200 and b"obligatoire" in r.data


def test_chef_deplace_tache(app_, db_path):
    tid = models.ajouter_tache(db_path, "Déplacer")
    client_role(app_, "Chef").post(f"/statut/{tid}/En cours")
    assert models.obtenir_tache(db_path, tid)["statut"] == "En cours"


# ---------- Tests des droits d'accès (rôles) ----------
def test_membre_ne_peut_pas_supprimer(app_, db_path):
    tid = models.ajouter_tache(db_path, "Protégée", assigne_a="Ali")
    r = client_role(app_, "Membre", "Ali").post(f"/supprimer/{tid}")
    assert r.status_code == 403
    assert models.obtenir_tache(db_path, tid) is not None


def test_membre_ne_peut_pas_ajouter(app_):
    assert client_role(app_, "Membre", "Ali").get("/ajouter").status_code == 403


def test_membre_change_statut_de_sa_tache(app_, db_path):
    tid = models.ajouter_tache(db_path, "À moi", assigne_a="Ali")
    r = client_role(app_, "Membre", "ali").post(f"/statut/{tid}/Terminé")
    assert r.status_code == 302
    assert models.obtenir_tache(db_path, tid)["statut"] == "Terminé"


def test_membre_ne_change_pas_tache_dun_autre(app_, db_path):
    tid = models.ajouter_tache(db_path, "Pas à moi", assigne_a="Sara")
    r = client_role(app_, "Membre", "Ali").post(f"/statut/{tid}/Terminé")
    assert r.status_code == 403
    assert models.obtenir_tache(db_path, tid)["statut"] == "À faire"


def test_observateur_lecture_seule(app_, db_path):
    tid = models.ajouter_tache(db_path, "Lecture")
    c = client_role(app_, "Observateur")
    assert c.get("/").status_code == 200
    assert c.get("/statistiques").status_code == 200
    assert c.post(f"/statut/{tid}/Terminé").status_code == 403
    assert c.post(f"/supprimer/{tid}").status_code == 403


def test_membre_pas_de_statistiques(app_):
    assert client_role(app_, "Membre", "Ali").get("/statistiques").status_code == 403


def test_mes_taches_filtre(app_, db_path):
    models.ajouter_tache(db_path, "Tâche Ali", assigne_a="Ali")
    models.ajouter_tache(db_path, "Tâche Sara", assigne_a="Sara")
    r = client_role(app_, "Membre", "Ali").get("/mes-taches")
    assert "Tâche Ali".encode() in r.data and "Tâche Sara".encode() not in r.data


def test_nom_reconnu_voir_tout_mais_agir_sur_les_siennes(app_, db_path):
    a = models.ajouter_tache(db_path, "Tâche khalil", assigne_a="khalil")
    b = models.ajouter_tache(db_path, "Tâche yacin", assigne_a="yacin")
    c = client_role(app_, "Membre", "yacin")
    page = c.get("/").data
    assert "Tâche khalil".encode() in page and "Tâche yacin".encode() in page  # voit toute l'équipe
    assert c.post(f"/statut/{b}/Terminé").status_code == 302                    # agit sur la sienne
    assert c.post(f"/statut/{a}/Terminé").status_code == 403                    # pas sur celle de khalil
