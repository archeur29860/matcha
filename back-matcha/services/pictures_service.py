from flask import g
from database.connection import get_db
from utils.exceptions import ValidationError, NotFoundError, AppError
from psycopg.errors import IntegrityError

def register_file_location(filename):
    user_id = g.current_user_id

    db = get_db()

    try:
        with db.cursor() as cursor:

            # Récupérer le prochain index disponible
            cursor.execute(
                """
                SELECT COALESCE(
                    (
                        SELECT MIN(i + 1)
                        FROM generate_series(0, 4) AS i
                        WHERE NOT EXISTS (
                            SELECT 1
                            FROM pictures
                            WHERE user_id = %s
                            AND index = i + 1
                        )
                    ),
                    6
                )
                """,
                (user_id,)
            )

            picture_index = cursor.fetchone()["coalesce"]


            # Insérer la nouvelle photo
            cursor.execute(
                """
                INSERT INTO pictures (
                    user_id,
                    index,
                    url
                )
                VALUES (%s, %s, %s)
                RETURNING *
                """,
                (
                    user_id,
                    picture_index,
                    filename,
                ),
            )

            new_picture = cursor.fetchone()

            print(f"filename={filename}", flush=True)
            print(f"picture_index={picture_index}", flush=True)
            print(f"new_picture={new_picture}", flush=True)
            # Définir comme photo de profil uniquement si aucune n'existe
            cursor.execute(
                """
                UPDATE userProfile
                SET picture_profile_index = %s
                WHERE user_id = %s
                  AND picture_profile_index IS NULL
                """,
                (picture_index, user_id)
            )

        db.commit()

        return new_picture

    except IntegrityError as e:
        db.rollback()

        constraint = e.diag.constraint_name

        if constraint == "fk_user":
            raise AppError(
                code="USER_NOT_FOUND",
                message="The user does not exist",
                status_code=404,
            )

        if constraint == "pk_pictures":
            raise AppError(
                code="PICTURE_ALREADY_EXISTS",
                message="A picture with this index already exists",
                status_code=409,
            )

        if constraint == "max_pictures":
            raise AppError(
                code="MAX_PICTURES_REACHED",
                message="You cannot upload more than 5 pictures",
                status_code=409,
            )

        raise AppError(
            code="INTEGRITY_ERROR",
            message="The picture could not be uploaded",
            status_code=409,
        )

    except Exception:
        db.rollback()
        raise

def delete_pictures(index):
    
    user_id = g.current_user_id
    
    db = get_db()

    try:
        with db.cursor() as cursor:

            # Récupérer le prochain index disponible
            cursor.execute(
                """
                DELETE FROM pictures
                WHERE user_id=%s
                AND index=%s
                RETURNING
                    user_id,
                    id
                """,
                (
                    user_id,
                    id_pic,
                ),
            )
            
            picture = cursor.fetchone()

        # Aucune relation trouvée
        if picture is None:
            db.rollback()
            raise NotFoundError

        db.commit()

        return picture

    except Exception:
        db.rollback()
        raise

    