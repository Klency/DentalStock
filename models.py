from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Fournisseur(db.Model):
    __tablename__ = "fournisseur"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(120), nullable=False, unique=True)
    email = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    associations = db.relationship(
        "ItemFournisseur", back_populates="fournisseur", lazy="dynamic"
    )

    @property
    def items(self):
        """Liste des items associés (résout via la table d'association)."""
        return [a.item for a in self.associations]

    @property
    def nb_items(self) -> int:
        """Nombre d'items associés (une requête COUNT, plus efficace que len(items))."""
        return self.associations.count()


class Item(db.Model):
    __tablename__ = "item"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), nullable=False)
    quantite = db.Column(db.Integer, nullable=False, default=0)
    stock_min = db.Column(db.Integer, nullable=False, default=0)
    stock_max = db.Column(db.Integer, nullable=False, default=0)
    unite = db.Column(db.String(50), nullable=False, default="unité")
    image_filename = db.Column(db.String(255), nullable=True)
    archive = db.Column(db.Boolean, nullable=False, default=False)

    associations = db.relationship(
        "ItemFournisseur",
        back_populates="item",
        lazy="joined",
        cascade="all, delete-orphan",
    )
    categories_assoc = db.relationship(
        "ItemCategorie",
        back_populates="item",
        lazy="joined",
        cascade="all, delete-orphan",
    )
    mouvements = db.relationship(
        "Mouvement",
        backref="item",
        lazy=True,
        cascade="all, delete-orphan",
    )

    @property
    def categories(self):
        return sorted((ic.categorie for ic in self.categories_assoc), key=lambda c: c.nom)

    @property
    def reference(self):
        """Référence du fournisseur par défaut (None si pas de fournisseur ou pas de référence)."""
        defaut = self.fournisseur_defaut
        if defaut is None:
            return None
        asso = next(
            (a for a in self.associations if a.fournisseur_id == defaut.id),
            None,
        )
        return asso.reference if asso else None

    def reference_pour(self, fournisseur_id: int) -> str | None:
        """Référence pour un fournisseur précis (None si l'association n'existe pas)."""
        asso = next(
            (a for a in self.associations if a.fournisseur_id == fournisseur_id),
            None,
        )
        return asso.reference if asso else None

    def paquet_pour(self, fournisseur_id: int) -> int | None:
        """Nombre d'unités par paquet pour ce fournisseur (None = commande à l'unité)."""
        asso = next(
            (a for a in self.associations if a.fournisseur_id == fournisseur_id),
            None,
        )
        return asso.paquet_quantite if asso else None

    def libelle_paquet_pour(self, fournisseur_id: int) -> str:
        """Mot du conditionnement pour ce fournisseur ('paquet' par défaut, sinon 'carton', 'blister'...)."""
        asso = next(
            (a for a in self.associations if a.fournisseur_id == fournisseur_id),
            None,
        )
        return asso.paquet_libelle if (asso and asso.paquet_libelle) else "paquet"

    @property
    def references_par_fournisseur(self) -> dict:
        """Dict {fournisseur_id: reference} pour cet item."""
        return {a.fournisseur_id: a.reference for a in self.associations}

    @property
    def conditionnements_par_fournisseur(self) -> dict:
        """Dict {fournisseur_id: {reference, paquet_quantite, paquet_libelle}} pour cet item."""
        return {
            a.fournisseur_id: {
                "reference": a.reference or "",
                "paquet_quantite": a.paquet_quantite,
                "paquet_libelle": a.paquet_libelle or "paquet",
            }
            for a in self.associations
        }

    @property
    def fournisseurs(self):
        return [a.fournisseur for a in self.associations]

    @property
    def fournisseur_defaut(self):
        for a in self.associations:
            if a.is_default:
                return a.fournisseur
        # Fallback : premier fournisseur si pas de défaut explicite
        return self.associations[0].fournisseur if self.associations else None

    @property
    def statut(self):
        if self.quantite <= self.stock_min:
            return "critique"
        if self.quantite <= self.stock_min * 1.2:
            return "bas"
        return "ok"

    @property
    def a_commander(self):
        if self.quantite <= self.stock_min:
            return max(self.stock_max - self.quantite, 0)
        return 0


class ItemFournisseur(db.Model):
    __tablename__ = "item_fournisseur"

    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), primary_key=True)
    fournisseur_id = db.Column(db.Integer, db.ForeignKey("fournisseur.id"), primary_key=True)
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    reference = db.Column(db.String(100), nullable=True)
    # Conditionnement de commande :
    #  - NULL : commande à l'unité (comportement classique)
    #  - >0   : commande par paquet ; valeur = nombre d'unités par paquet
    paquet_quantite = db.Column(db.Integer, nullable=True)
    # Mot du conditionnement affiché et réutilisé dans la commande :
    #  - NULL/vide : on affiche "paquet" par défaut
    #  - sinon     : "carton", "blister", "boîte"... (n'a de sens que si paquet_quantite > 0)
    paquet_libelle = db.Column(db.String(30), nullable=True)

    item = db.relationship("Item", back_populates="associations")
    fournisseur = db.relationship("Fournisseur", back_populates="associations")


class Mouvement(db.Model):
    __tablename__ = "mouvement"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    delta = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    # commentaire libre (ex: "Réception commande #12")
    note = db.Column(db.String(200), nullable=True)


class Commande(db.Model):
    __tablename__ = "commande"

    id = db.Column(db.Integer, primary_key=True)
    fournisseur_id = db.Column(db.Integer, db.ForeignKey("fournisseur.id"), nullable=True)
    destinataire = db.Column(db.String(200), nullable=False)
    sujet = db.Column(db.String(300), nullable=False)
    corps = db.Column(db.Text, nullable=False)
    date_envoi = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    date_reception = db.Column(db.DateTime, nullable=True)
    # statut: envoyee, recue, annulee
    statut = db.Column(db.String(20), nullable=False, default="envoyee")

    fournisseur = db.relationship("Fournisseur")
    lignes = db.relationship(
        "LigneCommande",
        backref="commande",
        lazy="joined",
        cascade="all, delete-orphan",
    )


class LigneCommande(db.Model):
    __tablename__ = "ligne_commande"

    id = db.Column(db.Integer, primary_key=True)
    commande_id = db.Column(db.Integer, db.ForeignKey("commande.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=True)
    # Snapshot du nom/unite pour préserver l'historique si l'item est renommé/supprimé
    nom_snapshot = db.Column(db.String(200), nullable=False)
    unite_snapshot = db.Column(db.String(50), nullable=False, default="unité")
    quantite = db.Column(db.Integer, nullable=False)  # quantité commandée
    quantite_recue = db.Column(db.Integer, nullable=True)  # renseignée à la réception
    # Ligne retirée de la commande (fournisseur en rupture, etc.) : le reliquat
    # non reçu n'est plus attendu et l'item repasse dans « À commander ».
    annulee = db.Column(db.Boolean, nullable=False, default=False)

    item = db.relationship("Item")


class Categorie(db.Model):
    __tablename__ = "categorie"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False, unique=True)
    # Couleur au format hex CSS, ex: "#0d6efd"
    couleur = db.Column(db.String(7), nullable=False, default="#6c757d")

    items_assoc = db.relationship(
        "ItemCategorie", back_populates="categorie", cascade="all, delete-orphan"
    )

    @property
    def nb_items(self) -> int:
        return len(self.items_assoc)


class ItemCategorie(db.Model):
    __tablename__ = "item_categorie"

    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), primary_key=True)
    categorie_id = db.Column(db.Integer, db.ForeignKey("categorie.id"), primary_key=True)

    item = db.relationship("Item", back_populates="categories_assoc")
    categorie = db.relationship("Categorie", back_populates="items_assoc")


class Parametres(db.Model):
    __tablename__ = "parametres"

    # Toujours une seule ligne, id = 1
    id = db.Column(db.Integer, primary_key=True, default=1)
    cabinet_nom = db.Column(db.String(200), nullable=True)
    cabinet_signature = db.Column(db.Text, nullable=True)
    app_password = db.Column(db.String(200), nullable=True)
    smtp_host = db.Column(db.String(200), nullable=True)
    smtp_port = db.Column(db.Integer, nullable=True)
    smtp_user = db.Column(db.String(200), nullable=True)
    smtp_password = db.Column(db.String(200), nullable=True)
    smtp_from = db.Column(db.String(200), nullable=True)

    @classmethod
    def get(cls):
        """Retourne l'unique ligne de paramètres, la crée si absente."""
        p = db.session.get(cls, 1)
        if p is None:
            p = cls(id=1)
            db.session.add(p)
            db.session.commit()
        return p


# --- Commandes en cours -----------------------------------------------------

# Statuts d'une commande pour laquelle du stock est encore *attendu*
# (envoyée mais pas reçue, ou reçue partiellement). On exclut volontairement
# "recue", "annulee" et "en_traitement" (déjà reçue, en cours de correction).
STATUTS_COMMANDE_OUVERTE = ("envoyee", "recue_incomplete")


def quantites_en_commande(item_ids=None) -> dict:
    """Quantité encore attendue par item, pour les commandes en cours.

    Renvoie un dict {item_id: quantité_attendue} où la quantité est la somme,
    sur toutes les commandes ouvertes, de (quantité commandée − déjà reçue).
    Seuls les items avec un reliquat > 0 figurent dans le résultat.

    item_ids : si fourni, restreint le calcul à ces items (optimise la liste).
    """
    total = db.func.sum(
        LigneCommande.quantite - db.func.coalesce(LigneCommande.quantite_recue, 0)
    )
    q = (
        db.session.query(LigneCommande.item_id, total)
        .join(Commande, LigneCommande.commande_id == Commande.id)
        .filter(Commande.statut.in_(STATUTS_COMMANDE_OUVERTE))
        .filter(LigneCommande.item_id.isnot(None))
        .filter(LigneCommande.annulee.is_(False))
        .group_by(LigneCommande.item_id)
    )
    if item_ids is not None:
        ids = list(item_ids)
        if not ids:
            return {}
        q = q.filter(LigneCommande.item_id.in_(ids))

    resultat = {}
    for item_id, attendu in q.all():
        attendu = int(attendu or 0)
        if attendu > 0:
            resultat[item_id] = attendu
    return resultat
