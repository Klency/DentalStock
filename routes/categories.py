import re

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models import Categorie, db
from routes.auth import login_required

categories_bp = Blueprint("categories", __name__, url_prefix="/categories")

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _normaliser_couleur(c: str) -> str:
    c = (c or "").strip()
    return c if HEX_RE.match(c) else "#6c757d"


@categories_bp.route("/")
@login_required
def liste():
    categories = Categorie.query.order_by(Categorie.nom).all()
    return render_template("categories/liste.html", categories=categories)


@categories_bp.route("/nouveau", methods=["GET", "POST"])
@login_required
def nouveau():
    if request.method == "POST":
        cat = Categorie(
            nom=request.form["nom"].strip(),
            couleur=_normaliser_couleur(request.form.get("couleur")),
        )
        db.session.add(cat)
        db.session.commit()
        flash(f"Catégorie « {cat.nom} » créée.", "success")
        return redirect(url_for("categories.liste"))
    return render_template("categories/form.html", categorie=None)


@categories_bp.route("/<int:categorie_id>/editer", methods=["GET", "POST"])
@login_required
def editer(categorie_id):
    cat = db.get_or_404(Categorie, categorie_id)
    if request.method == "POST":
        cat.nom = request.form["nom"].strip()
        cat.couleur = _normaliser_couleur(request.form.get("couleur"))
        db.session.commit()
        flash(f"Catégorie « {cat.nom} » mise à jour.", "success")
        return redirect(url_for("categories.liste"))
    return render_template("categories/form.html", categorie=cat)


@categories_bp.route("/<int:categorie_id>/supprimer", methods=["POST"])
@login_required
def supprimer(categorie_id):
    cat = db.get_or_404(Categorie, categorie_id)
    nom = cat.nom
    db.session.delete(cat)  # cascade supprime aussi les associations
    db.session.commit()
    flash(f"Catégorie « {nom} » supprimée.", "success")
    return redirect(url_for("categories.liste"))
