
from database.connection import get_db
import traceback


def get_list_pref_profile(
    user_id,
    limit=20,
    cursor=None,
    min_age=None,
    max_age=None,
    min_popularity=None,
    max_popularity=None,
    city=None,
    department=None,
    tags=None,
    sort_by="suggestion_score",
    order="desc"
):
    db = get_db()

    # --------------------------------------------------
    # VALIDATION DES PARAMÈTRES
    # --------------------------------------------------

    sort_options = {
        "age": "age_years",
        "localisation": "distance_km",
        "popularity": "popularity",
        "tags": "common_tags",
        "suggestion_score": "suggestion_score"
    }

    if sort_by not in sort_options:
        sort_by = "suggestion_score"

    if not isinstance(order, str) or order.lower() not in ("asc", "desc"):
        order = "desc"

    sort_order = order.upper()
    sort_column = sort_options[sort_by]

    try:
        offset = int(cursor) if cursor is not None else 0
    except (ValueError, TypeError):
        raise ValueError("Cursor invalide")

    if offset < 0:
        raise ValueError("Cursor invalide")

    if limit < 1 or limit > 100:
        raise ValueError("Limit doit être compris entre 1 et 100")

    if tags is not None:
        try:
            tags = [int(tag) for tag in tags]
        except (ValueError, TypeError):
            raise ValueError("Tags invalides")

        if not tags:
            tags = None

    # --------------------------------------------------
    # REQUÊTE SQL
    # --------------------------------------------------

    query = f"""
        WITH logged_user AS (
            SELECT
                u.id,
                up.gender,
                up.gender_pref,
                up.tags,
                loc.city,
                loc.district,
                loc.lat,
                loc.long,
                loc.gps_consent
            FROM users u
            JOIN userprofile up
                ON up.user_id = u.id
            LEFT JOIN localisation loc
                ON loc.user_id = u.id
            WHERE u.id = %s
        ),

        candidates AS (
            SELECT
                up.user_id,
                u.username,

                DATE_PART(
                    'year',
                    AGE(CURRENT_DATE, up.age)
                )::INTEGER AS age_years,

                CASE
                    WHEN loc.user_id IS NOT NULL THEN
                        JSON_BUILD_OBJECT(
                            'city', loc.city,
                            'district', loc.district,
                            'department', loc.department
                        )
                    ELSE NULL
                END AS location,

                u.is_online AS online,

                COALESCE((
                    SELECT JSON_AGG(
                        JSON_BUILD_OBJECT(
                            'id', t.id,
                            'label', t.label
                        )
                    )
                    FROM UNNEST(
                        COALESCE(up.tags, ARRAY[]::INT[])
                    ) AS candidate_tags(tag_id)
                    JOIN tags t
                        ON t.id = candidate_tags.tag_id
                ), '[]'::JSON) AS tags,

                COALESCE(up.bio, '') AS bio,

                p.url AS image,

                COALESCE(up.popularity, 0) AS popularity,

                -- Nombre de tags communs
                (
                    SELECT COUNT(*)
                    FROM UNNEST(
                        COALESCE(up.tags, ARRAY[]::INT[])
                    ) AS candidate(candidate_tag)
                    WHERE candidate.candidate_tag = ANY(
                        COALESCE(lu.tags, ARRAY[]::INT[])
                    )
                ) AS common_tags,

                -- Même ville
                (
                    loc.city IS NOT NULL
                    AND loc.city = lu.city
                ) AS same_city,

                -- Même quartier
                (
                    loc.district IS NOT NULL
                    AND loc.district = lu.district
                ) AS same_district,

                -- Distance GPS en kilomètres
                -- Calcul uniquement si les deux utilisateurs
                -- ont accepté l'utilisation de leur GPS.
                CASE
                    WHEN loc.gps_consent IS TRUE
                     AND lu.gps_consent IS TRUE
                    THEN
                        6371 * 2 * ASIN(
                            SQRT(
                                LEAST(
                                    1.0,
                                    GREATEST(
                                        0.0,
                                        POWER(
                                            SIN(
                                                RADIANS(loc.lat - lu.lat) / 2
                                            ), 2
                                        )
                                        +
                                        COS(RADIANS(lu.lat))
                                        * COS(RADIANS(loc.lat))
                                        * POWER(
                                            SIN(
                                                RADIANS(loc.long - lu.long) / 2
                                            ), 2
                                        )
                                    )
                                )
                            )
                        )
                    ELSE NULL
                END AS distance_km

            FROM userprofile up

            JOIN users u
                ON u.id = up.user_id

            LEFT JOIN localisation loc
                ON loc.user_id = up.user_id

            LEFT JOIN pictures p
                ON p.user_id = up.user_id
                AND p.index = up.picture_profile_index

            CROSS JOIN logged_user lu

            WHERE
                -- Exclure son propre profil
                up.user_id <> lu.id

                -- Compatibilité des préférences
                AND up.gender = ANY(
                    COALESCE(
                        lu.gender_pref,
                        ARRAY['Male', 'Female', 'Other']::gender_type[]
                    )
                )

                AND lu.gender = ANY(
                    COALESCE(
                        up.gender_pref,
                        ARRAY['Male', 'Female', 'Other']::gender_type[]
                    )
                )

                -- Exclure les utilisateurs bloqués
                AND NOT EXISTS (
                    SELECT 1
                    FROM blocked b
                    WHERE
                        (
                            b.user_id = lu.id
                            AND b.user_id_blocked = up.user_id
                        )
                        OR
                        (
                            b.user_id = up.user_id
                            AND b.user_id_blocked = lu.id
                        )
                )

                -- Filtre âge minimum
                AND (
                    %s::INTEGER IS NULL
                    OR DATE_PART(
                        'year',
                        AGE(CURRENT_DATE, up.age)
                    ) >= %s::INTEGER
                )

                -- Filtre âge maximum
                AND (
                    %s::INTEGER IS NULL
                    OR DATE_PART(
                        'year',
                        AGE(CURRENT_DATE, up.age)
                    ) <= %s::INTEGER
                )

                -- Filtre popularité minimum
                AND (
                    %s::INTEGER IS NULL
                    OR up.popularity >= %s::INTEGER
                )

                -- Filtre popularité maximum
                AND (
                    %s::INTEGER IS NULL
                    OR up.popularity <= %s::INTEGER
                )

                -- Filtre ville
                AND (
                    %s::TEXT IS NULL
                    OR loc.city ILIKE %s::TEXT
                )

                -- Filtre département
                AND (
                    %s::TEXT IS NULL
                    OR loc.department ILIKE %s::TEXT
                )

                -- Au moins un tag sélectionné en commun
                AND (
                    %s::INT[] IS NULL
                    OR up.tags && %s::INT[]
                )
        ),

        ranked AS (
            SELECT
                *,
                (
                    CASE
                        WHEN same_city THEN 1000
                        ELSE 0
                    END
                    +
                    CASE
                        WHEN same_district THEN 300
                        ELSE 0
                    END
                    +
                    common_tags * 20
                    +
                    CASE
                        WHEN distance_km IS NOT NULL
                        THEN GREATEST(0, 100 - distance_km)
                        ELSE 0
                    END
                    +
                    LN(1 + popularity) * 10
                ) AS suggestion_score
            FROM candidates
        )

        SELECT *
        FROM ranked

        ORDER BY
            {sort_column} {sort_order} NULLS LAST,
            user_id ASC

        LIMIT %s OFFSET %s
    """

    # --------------------------------------------------
    # PARAMÈTRES SQL
    # --------------------------------------------------

    params = (
        user_id,

        min_age, min_age,
        max_age, max_age,

        min_popularity, min_popularity,
        max_popularity, max_popularity,

        city,
        f"%{city}%" if city else None,

        department,
        f"%{department}%" if department else None,

        tags,
        tags,

        limit + 1,
        offset
    )

    # --------------------------------------------------
    # EXÉCUTION SQL
    # --------------------------------------------------

    try:
        print("=== SUGGESTIONS SERVICE : DEBUT ===", flush=True)
        print("USER ID :", user_id, flush=True)
        print("SORT :", sort_column, sort_order, flush=True)
        print("OFFSET :", offset, flush=True)
        print("LIMIT :", limit, flush=True)

        with db.cursor() as db_cursor:
            db_cursor.execute(query, params)
            rows = db_cursor.fetchall()

        print("NOMBRE DE PROFILS SQL :", len(rows), flush=True)

        has_more = len(rows) > limit
        rows = rows[:limit]

        profiles = []

        for row in rows:
            profiles.append({
                "user_id": str(row["user_id"]),
                "username": row["username"],
                "age": row["age_years"],
                "location": row["location"],
                "online": row["online"],
                "tags": row["tags"] or [],
                "bio": row["bio"],
                "image": row["image"] or "",
                "popularity": row["popularity"]
            })

        next_cursor = (
            str(offset + limit)
            if has_more
            else None
        )

        result = {
            "profiles": profiles,
            "next_cursor": next_cursor,
            "has_more": has_more
        }

        print("=== SUGGESTIONS SERVICE : FIN ===", flush=True)

        return result

    except Exception as e:
        print(
            "ERREUR DANS get_list_pref_profile :",
            repr(e),
            flush=True
        )

        traceback.print_exc()

        db.rollback()
        raise
