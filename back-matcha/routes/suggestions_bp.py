
from flask import Blueprint, request, g
from services.suggestions_service import get_list_pref_profile
from utils.response import success, error
from utils.exceptions import AppError
import traceback

suggestions_bp = Blueprint(
    "suggestions",
    __name__,
    url_prefix="/api/suggestions"
)


@suggestions_bp.route("/", methods=["GET"])
def get_suggestions():

    print("=== GET SUGGESTIONS : DEBUT ===", flush=True)

    try:
        # Utilisateur authentifié
        user_id = g.current_user_id

        print("USER ID :", user_id, flush=True)

        # Filtres âge
        min_age = request.args.get("min_age", type=int)
        max_age = request.args.get("max_age", type=int)

        # Filtres popularité
        min_popularity = request.args.get(
            "min_popularity",
            type=int
        )
        max_popularity = request.args.get(
            "max_popularity",
            type=int
        )

        # Localisation
        city = request.args.get("city")
        department = request.args.get("department")

        # Tags
        tags_param = request.args.get("tags")
        tags = None

        if tags_param:
            try:
                tags = [
                    int(tag)
                    for tag in tags_param.split(",")
                ]
            except ValueError:
                return error(
                    "INVALID_TAGS",
                    "Les identifiants des tags doivent être des entiers.",
                    400
                )

        # Tri
        sort_by = request.args.get(
            "sort_by",
            "suggestion_score"
        )

        order = request.args.get("order", "desc")

        # Pagination
        limit = request.args.get(
            "limit",
            default=20,
            type=int
        )

        cursor = request.args.get("cursor")

        print(
            "FILTRES :",
            request.args.to_dict(),
            flush=True
        )

        # Validations
        if limit is None or limit < 1 or limit > 100:
            return error(
                "INVALID_LIMIT",
                "La limite doit être comprise entre 1 et 100.",
                400
            )

        if (
            min_age is not None
            and max_age is not None
            and min_age > max_age
        ):
            return error(
                "INVALID_AGE_RANGE",
                "L'âge minimum ne peut pas dépasser l'âge maximum.",
                400
            )

        if (
            min_popularity is not None
            and max_popularity is not None
            and min_popularity > max_popularity
        ):
            return error(
                "INVALID_POPULARITY_RANGE",
                "La popularité minimum ne peut pas dépasser la popularité maximum.",
                400
            )

        if order not in ("asc", "desc"):
            return error(
                "INVALID_ORDER",
                "L'ordre doit être 'asc' ou 'desc'.",
                400
            )

        allowed_sort = {
            "age",
            "localisation",
            "popularity",
            "tags",
            "suggestion_score"
        }

        if sort_by not in allowed_sort:
            return error(
                "INVALID_SORT",
                "Le critère de tri demandé est invalide.",
                400
            )

        # Appel du service
        result = get_list_pref_profile(
            user_id=user_id,
            limit=limit,
            cursor=cursor,
            min_age=min_age,
            max_age=max_age,
            min_popularity=min_popularity,
            max_popularity=max_popularity,
            city=city,
            department=department,
            tags=tags,
            sort_by=sort_by,
            order=order
        )

        if result is None:
            raise RuntimeError(
                "get_list_pref_profile() a retourné None"
            )

        print("=== GET SUGGESTIONS : FIN ===", flush=True)

        return success(result, 200)

    except AppError as e:
        return error(
            e.code,
            e.message,
            e.status_code,
            e.details
        )

    except ValueError as e:
        print("VALUE ERROR :", repr(e), flush=True)

        return error(
            "VALIDATION_ERROR",
            str(e),
            400
        )

    except Exception as e:
        print("EXCEPTION :", repr(e), flush=True)
        traceback.print_exc()

        return error(
            "INTERNAL_ERROR",
            "Une erreur interne est survenue lors de la récupération des suggestions.",
            500
        )
