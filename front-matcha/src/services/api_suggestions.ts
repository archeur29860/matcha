import { getAuthHeaders } from "@/services/api_authenticate";
import type { Tag } from "@/types/profile";

export interface ProfileSearchFilters {
    min_age?: number;
    max_age?: number;
    min_popularity?: number;
    max_popularity?: number;
    city?: string;
    department?: string;
    tags?: number[];
    sort_by?: string;
    order?: "asc" | "desc";
}

export async function get_userProfile_list(
    user_id: string,
    limit: number = 20,
    cursor: string | null = null,
    filters: ProfileSearchFilters = {}
) {
    const params = new URLSearchParams();

    params.set("limit", String(limit));

    if (cursor) {
        params.set("cursor", cursor);
    }

    // Construction dynamique des paramètres
    Object.entries(filters).forEach(([key, value]) => {
        if (
            value !== undefined &&
            value !== null &&
            value !== ""
        ) {
            if (Array.isArray(value)) {
                if (value.length > 0) {
                    params.set(key, value.join(","));
                }
            } else {
                params.set(key, String(value));
            }
        }
    });

    const response = await fetch(
        `http://localhost:5000/api/suggestions/?${params.toString()}`,
        {
            method: "GET",
            headers: getAuthHeaders(),
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Erreur lors de la récupération des profils");
    }

    return data;
}

export async function get_tags() {

    const response = await fetch(
        `http://localhost:5000/api/tags/`,
        {
            method: "GET",
            headers: getAuthHeaders(),
        }
    );
    
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Erreur lors de la récupération des tags");
    }
    const responseData = data?.data ?? data;

    const tags = Array.isArray(responseData)
        ? responseData
        : responseData?.tags;

    if (!Array.isArray(tags)) {
        throw new Error(
            'Le format de réponse de l’API des tags est invalide.'
        );
    }

    return tags.map((tag: Tag) => ({
        id: String(tag.id),
        label: tag.label,
    }));
}