"""Migration de schéma maison (sans Alembic, pour rester léger).

Appelée à chaque démarrage. Idempotente : ne fait que ce qui manque.
- Ajoute image_filename à la table item si absent
- Ajoute note à la table mouvement si absent
- Migre item.fournisseur_id (ancien schéma) vers item_fournisseur
"""
from sqlalchemy import inspect, text

from models import db


def _column_existe(inspector, table: str, colonne: str) -> bool:
    if table not in inspector.get_table_names():
        return False
    return colonne in {c["name"] for c in inspector.get_columns(table)}


def migrer():
    engine = db.engine
    inspector = inspect(engine)

    # 1. Ajouter item.image_filename si absent
    if inspector.has_table("item") and not _column_existe(inspector, "item", "image_filename"):
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE item ADD COLUMN image_filename VARCHAR(255)"))
        inspector = inspect(engine)

    # 2. Ajouter mouvement.note si absent
    if inspector.has_table("mouvement") and not _column_existe(inspector, "mouvement", "note"):
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE mouvement ADD COLUMN note VARCHAR(200)"))

    # 2bis. Ajouter ligne_commande.quantite_recue si absent
    if inspector.has_table("ligne_commande") and not _column_existe(
        inspector, "ligne_commande", "quantite_recue"
    ):
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE ligne_commande ADD COLUMN quantite_recue INTEGER"))

    # 2ter. Ajouter item.reference si absent
    if inspector.has_table("item") and not _column_existe(inspector, "item", "reference"):
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE item ADD COLUMN reference VARCHAR(100)"))

    # 2quater. Ajouter item.archive si absent
    if inspector.has_table("item") and not _column_existe(inspector, "item", "archive"):
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE item ADD COLUMN archive BOOLEAN NOT NULL DEFAULT 0")
            )

    # 2quinquies. Ajouter item_fournisseur.reference si absent + migrer
    # l'ancienne valeur item.reference vers le fournisseur par défaut
    inspector = inspect(engine)
    if inspector.has_table("item_fournisseur") and not _column_existe(
        inspector, "item_fournisseur", "reference"
    ):
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE item_fournisseur ADD COLUMN reference VARCHAR(100)")
            )
        # Si l'ancienne colonne item.reference existe encore, recopier sa
        # valeur sur l'association marquée par défaut.
        inspector = inspect(engine)
        if _column_existe(inspector, "item", "reference"):
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE item_fournisseur "
                        "SET reference = ("
                        "  SELECT reference FROM item "
                        "  WHERE item.id = item_fournisseur.item_id"
                        ") "
                        "WHERE is_default = 1 "
                        "  AND reference IS NULL"
                    )
                )

    # 2sexies. Ajouter item_fournisseur.paquet_quantite si absent
    inspector = inspect(engine)
    if inspector.has_table("item_fournisseur") and not _column_existe(
        inspector, "item_fournisseur", "paquet_quantite"
    ):
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE item_fournisseur ADD COLUMN paquet_quantite INTEGER")
            )

    # 2septies. Ajouter item_fournisseur.paquet_libelle si absent
    #  (mot personnalisable du conditionnement : "paquet", "carton", "blister"...)
    inspector = inspect(engine)
    if inspector.has_table("item_fournisseur") and not _column_existe(
        inspector, "item_fournisseur", "paquet_libelle"
    ):
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE item_fournisseur ADD COLUMN paquet_libelle VARCHAR(30)")
            )

    # 2octies. Ajouter ligne_commande.annulee si absent
    #  (ligne retirée d'une commande : l'item repasse dans « À commander »)
    inspector = inspect(engine)
    if inspector.has_table("ligne_commande") and not _column_existe(
        inspector, "ligne_commande", "annulee"
    ):
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE ligne_commande ADD COLUMN annulee BOOLEAN NOT NULL DEFAULT 0")
            )

    # 3. Migrer ancien item.fournisseur_id → item_fournisseur
    if _column_existe(inspector, "item", "fournisseur_id"):
        with engine.begin() as conn:
            deja_migre = conn.execute(
                text("SELECT COUNT(*) FROM item_fournisseur")
            ).scalar()
            if deja_migre == 0:
                conn.execute(
                    text(
                        "INSERT INTO item_fournisseur (item_id, fournisseur_id, is_default) "
                        "SELECT id, fournisseur_id, 1 FROM item "
                        "WHERE fournisseur_id IS NOT NULL"
                    )
                )
