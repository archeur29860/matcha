from psycopg.errors import IntegrityError

from database.connection import get_db
from utils.exceptions import AppError

def create_match(user_id_one, user_id_two):
    h_user, l_user = define_high_low_user_id(user_id_one, user_id_two)
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO matches (
                    user_low_id,
                    user_high_id
                )
                VALUES (
                    %s,
                    %s
                )
                RETURNING *
                """,
                (
                    l_user,
                    h_user,
                ),
            )

            new_match = cursor.fetchone()

        db.commit()

        return new_match

    except IntegrityError as e:
        db.rollback()

        constraint = e.diag.constraint_name

        # low user id n'existe pas
        if constraint == "fk_low_user":
            raise AppError(
                code="LOW_USER_NOT_FOUND",
                message="The user does not exist",
                status_code=404,
            )

        # high user id n'existe pas
        if constraint == "fk_high_user":
            raise AppError(
                code="HIGH_USER_NOT_FOUND",
                message="The user does not exist",
                status_code=404,
            )
        
        # match non unique
        if constraint == "unique_match_relation":
            raise AppError(
                code="NOT_UNIQUE_MATCH",
                message="Match already exist",
                status_code=409,
            )

        # IntegrityError non prévu
        raise AppError(
            code="INTEGRITY_ERROR",
            message="The match could not be created",
            status_code=409,
        )

    except Exception:
        db.rollback()
        raise

def delete_match(user_id_one, user_id_two):
    h_user, l_user = define_high_low_user_id(user_id_one, user_id_two)
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM matches
                WHERE user_low_id = %s
                  AND user_high_id = %s
                RETURNING *
                """,
                (
                    l_user,
                    h_user,
                ),
            )

            deleted_match = cursor.fetchone()

        db.commit()

        if deleted_match is None:
            raise AppError(
                code="MATCH_NOT_FOUND",
                message="The match does not exist",
                status_code=404,
            )

        return deleted_match

    except AppError:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise

def define_high_low_user_id(user_id_one, user_id_two):
    '''Retourne l'id HIGH puis LOW (HIGH id > LOW id)
    pour l'instanciation de la table de matches.
    '''
    if user_id_one > user_id_two:
        return user_id_one, user_id_two
    return user_id_two, user_id_one

def get_matches(user_id):
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT * FROM matches
                WHERE
                user_low_id = %s OR
                user_high_id = %s
                """,
                (
                    user_id,
                    user_id,
                ),
            )

            matches = cursor.fetchall()

            return matches

    except Exception:
        db.rollback()
        raise

def get_user_inf_from_match(match, user_id):
    db = get_db()
    
    matched_user_id = (
        match["user_high_id"]
        if match["user_low_id"] == user_id
        else match["user_low_id"]
    )
    
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    u.id AS user_id,
                    u.username,
                    u.is_online,
                    pic.url AS main_pic
                FROM users u
                JOIN userProfile p
                    ON p.user_id = u.id
                LEFT JOIN pictures pic
                    ON pic.user_id = u.id
                    AND pic.index = p.picture_profile_index
                WHERE u.id = %s;
                """,
                (
                    matched_user_id,
                ),
            )
            
            user_res = cursor.fetchone()

            
            return {
                "id": match["id"],
                "user_low_id": match["user_low_id"],
                "user_high_id": match["user_high_id"],
                "user_id": user_res["user_id"],
                "username": user_res["username"],
                "is_online": user_res["is_online"],
                "main_pic": user_res["main_pic"]
            }

    except Exception:
        db.rollback()
        raise

def check_match_between(user_id_one, user_id_two):
    uid_h, uid_l = define_high_low_user_id(user_id_one, user_id_two)
    
    db = get_db()
    
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM matches
                    WHERE user_high_id = %s
                    AND user_low_id = %s
                )
                """,
                (uid_h, uid_l),
            )

            result = cursor.fetchone()
            return result["exists"]
    
    except Exception:
        db.rollback()
        raise