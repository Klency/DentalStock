from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models import Fournisseur, db
from routes.auth import login_required

fournisseurs_bp = Blueprint("fournisseurs", __name__, url_prefix="/fournisseurs")


@fournisseurs_bp.route("/")
@login_required
def liste():
    fournisseurs = Fournisseur.query.order_by(Fournisseur.nom).all()
    return render_template("fournisseurs/liste.html", fournisseurs=fournisseurs)


@fournisseurs_bp.route("/nouveau", methods=["GET", "POST"])
@login_required
def nouveau():
    if request.method == "POST":
        f = Fournisseur(
            nom=request.form["nom"].strip(),
            email=request.form.get("email", "").strip() or None,
            notes=request.form.get("notes", "").strip() or None,
        )
        db.session.add(f)
        db.session.commit()
        flash(f"Fournisseur « {f.nom} » créé.", "success")
        return redirect(url_for("fournisseurs.liste"))
    return render_template("fournisseurs/form.html", fournisseur=None)


@fournisseurs_bp.route("/<int:fournisseur_id>/editer", methods=["GET", "POST"])
@login_required
def editer(fournisseur_id):
    f = db.get_or_404(Fournisseur, fournisseur_id)
    if request.method == "POST":
        f.nom = request.form["nom"].strip()
        f.email = request.form.get("email", "").strip() or None
        f.notes = request.form.get("notes", "").strip() or None
        db.session.commit()
        flash(f"Fournisseur « {f.nom} » mis à jour.", "success")
        return redirect(url_for("fournisseurs.liste"))
    items_lies = sorted(f.items, key=lambda i: i.nom.lower())
    return render_template("fournisseurs/form.html", fournisseur=f, items_lies=items_lies)


@fournisseurs_bp.route("/<int:fournisseur_id>/detacher_items", methods=["POST"])
@login_required
def detacher_items(fournisseur_id):
    """Retire ce fournisseur de tous ses items (sans supprimer les items).

    Si ce fournisseur était le fournisseur par défaut de certains items,
    un autre fournisseur (s'il existe) est promu par défaut à sa place.
    """
    f = db.get_or_404(Fournisseur, fournisseur_id)
    nb = 0
    for asso in list(f.associations):
        item = asso.item
        if asso.is_default:
            # Trouver un autre fournisseur sur cet item pour le promouvoir
            autres = [a for a in item.associations if a.fournisseur_id != f.id]
            if autres:
                autres[0].is_default = True
        db.session.delete(asso)
        nb += 1
    db.session.commit()
    flash(
        f"Le fournisseur « {f.nom} » a été retiré de {nb} item(s). "
        "Vous pouvez maintenant le supprimer si besoin.",
        "success",
    )
    return redirect(url_for("fournisseurs.editer", fournisseur_id=f.id))


@fournisseurs_bp.route("/<int:fournisseur_id>/supprimer", methods=["POST"])
@login_required
def supprimer(fournisseur_id):
    f = db.get_or_404(Fournisseur, fournisseur_id)
    if f.items:
        flash(
            f"Impossible : « {f.nom} » est encore associé à {len(f.items)} item(s).",
            "warning",
        )
        return redirect(url_for("fournisseurs.liste"))
    db.session.delete(f)
    db.session.commit()
    flash(f"Fournisseur « {f.nom} » supprimé.", "success")
    return redirect(url_for("fournisseurs.liste"))
