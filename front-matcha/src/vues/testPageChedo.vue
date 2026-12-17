
<script setup lang="ts">
import { ref } from "vue";
import { get_userProfile_list } from "@/services/api_suggestions";
import type { Tag, ProfileCard } from "@/types/profile";

// ==================================================
// TYPES
// ==================================================

type SortBy =
    | "suggestion_score"
    | "age"
    | "localisation"
    | "popularity"
    | "tags";

type SortOrder = "asc" | "desc";

// ==================================================
// FILTRES
// ==================================================

const minAge = ref<number | undefined>(undefined);
const maxAge = ref<number | undefined>(undefined);

const minPopularity = ref<number | undefined>(undefined);
const maxPopularity = ref<number | undefined>(undefined);

const city = ref("");
const department = ref("");

const selectedTags = ref<number[]>([]);

const sortBy = ref<SortBy>("suggestion_score");
const order = ref<SortOrder>("desc");

// ==================================================
// DONNÉES
// ==================================================

const profiles = ref<ProfileCard[]>([]);

const loading = ref(false);
const error = ref("");

const limit = 20;
const nextCursor = ref<string | null>(null);
const hasMore = ref(false);

// Remplace par ton identifiant utilisateur connecté
const userId = ref("TON_UUID_UTILISATEUR");

// ==================================================
// CONSTRUCTION DYNAMIQUE DES FILTRES
// ==================================================

function buildFilters() {
    const filterRefs = {
        min_age: minAge,
        max_age: maxAge,
        min_popularity: minPopularity,
        max_popularity: maxPopularity,
        city,
        department,
        tags: selectedTags,
        sort_by: sortBy,
        order
    };

    return Object.fromEntries(
        Object.entries(filterRefs)
            .map(([key, value]) => [key, value.value])
            .filter(([key, value]) => {
                if (
                    value === undefined ||
                    value === null ||
                    value === ""
                ) {
                    return false;
                }

                if (Array.isArray(value) && value.length === 0) {
                    return false;
                }

                return true;
            })
    );
}

// ==================================================
// RECHERCHE DES PROFILS
// ==================================================

async function searchProfiles(reset = true) {
    if (loading.value) return;

    loading.value = true;
    error.value = "";

    try {
        if (reset) {
            profiles.value = [];
            nextCursor.value = null;
        }

        const filters = buildFilters();

        const result = await get_userProfile_list(
            userId.value,
            limit,
            reset ? null : nextCursor.value,
            filters
        );

        if (reset) {
            profiles.value = result.profiles;
        } else {
            profiles.value.push(...result.profiles);
        }

        nextCursor.value = result.next_cursor;
        hasMore.value = result.has_more;

    } catch (err) {
        error.value = err instanceof Error
            ? err.message
            : "Erreur lors de la recherche des profils";

    } finally {
        loading.value = false;
    }
}

// ==================================================
// PAGINATION
// ==================================================

function loadMore() {
    if (hasMore.value && !loading.value) {
        searchProfiles(false);
    }
}

// ==================================================
// RÉINITIALISATION
// ==================================================

function resetFilters() {
    minAge.value = undefined;
    maxAge.value = undefined;

    minPopularity.value = undefined;
    maxPopularity.value = undefined;

    city.value = "";
    department.value = "";

    selectedTags.value = [];

    sortBy.value = "suggestion_score";
    order.value = "desc";

    searchProfiles(true);
}

// ==================================================
// INITIALISATION
// ==================================================

searchProfiles();
</script>

<template>
    <main class="profile-search">

        <h1>Recherche de profils</h1>

        <!-- FILTRES -->
        <section class="filters">

            <h2>Âge</h2>

            <div>
                <label>Âge minimum</label>
                <input
                    v-model.number="minAge"
                    type="number"
                    min="18"
                    placeholder="Minimum"
                />
            </div>

            <div>
                <label>Âge maximum</label>
                <input
                    v-model.number="maxAge"
                    type="number"
                    min="18"
                    placeholder="Maximum"
                />
            </div>

            <h2>Popularité</h2>

            <div>
                <label>Popularité minimum</label>
                <input
                    v-model.number="minPopularity"
                    type="number"
                    min="0"
                />
            </div>

            <div>
                <label>Popularité maximum</label>
                <input
                    v-model.number="maxPopularity"
                    type="number"
                    min="0"
                />
            </div>

            <h2>Localisation</h2>

            <div>
                <label>Ville</label>
                <input
                    v-model="city"
                    type="text"
                    placeholder="Paris"
                />
            </div>

            <div>
                <label>Département</label>
                <input
                    v-model="department"
                    type="text"
                    placeholder="75"
                />
            </div>

            <h2>Tags</h2>

            <div class="tags">
                <label>
                    <input
                        type="checkbox"
                        v-model="selectedTags"
                        :value="1"
                    />
                    Sport
                </label>

                <label>
                    <input
                        type="checkbox"
                        v-model="selectedTags"
                        :value="2"
                    />
                    Musique
                </label>

                <label>
                    <input
                        type="checkbox"
                        v-model="selectedTags"
                        :value="3"
                    />
                    Voyage
                </label>

                <label>
                    <input
                        type="checkbox"
                        v-model="selectedTags"
                        :value="4"
                    />
                    Cinéma
                </label>
            </div>

            <h2>Tri</h2>

            <div>
                <label>Trier par</label>

                <select v-model="sortBy">
                    <option value="suggestion_score">
                        Suggestions
                    </option>
                    <option value="age">Âge</option>
                    <option value="localisation">Distance</option>
                    <option value="popularity">Popularité</option>
                    <option value="tags">Tags communs</option>
                </select>
            </div>

            <div>
                <label>Ordre</label>

                <select v-model="order">
                    <option value="desc">Décroissant</option>
                    <option value="asc">Croissant</option>
                </select>
            </div>

            <!-- ACTIONS -->
            <div class="actions">
                <button
                    @click="searchProfiles(true)"
                    :disabled="loading"
                >
                    Rechercher
                </button>

                <button
                    @click="resetFilters"
                    :disabled="loading"
                >
                    Réinitialiser
                </button>
            </div>

        </section>

        <!-- ERREUR -->
        <p v-if="error" class="error">
            {{ error }}
        </p>

        <!-- RÉSULTATS -->
        <section class="results">

            <h2>Résultats : {{ profiles.length }}</h2>

            <p v-if="loading">
                Chargement des profils...
            </p>

            <p v-else-if="profiles.length === 0">
                Aucun profil trouvé.
            </p>

            <article
                v-for="profile in profiles"
                :key="profile.user_id"
                class="profile-card"
            >
                <img
                    v-if="profile.image"
                    :src="profile.image"
                    :alt="profile.username"
                />

                <h3>{{ profile.username }}</h3>

                <p>{{ profile.age }} ans</p>

                <p v-if="profile.location">
                    {{ profile.location.city }},
                    {{ profile.location.department }}
                </p>

                <p>
                    {{ profile.bio }}
                </p>

                <p>
                    Popularité : {{ profile.popularity }}
                </p>

                <p>
                    {{ profile.online ? "En ligne" : "Hors ligne" }}
                </p>

                <div>
                    <span
                        v-for="tag in profile.tags"
                        :key="tag.id"
                    >
                        #{{ tag.label }}
                    </span>
                </div>
            </article>

            <!-- PAGINATION -->
            <button
                v-if="hasMore"
                @click="loadMore"
                :disabled="loading"
            >
                Charger plus
            </button>

        </section>

    </main>
</template>

<style scoped>
.profile-search {
    max-width: 900px;
    margin: auto;
    padding: 20px;
}

.filters {
    display: grid;
    gap: 12px;
    padding: 20px;
    border: 1px solid #ddd;
    border-radius: 10px;
}

.filters h2 {
    margin-top: 15px;
}

.filters input,
.filters select {
    padding: 8px;
    margin: 5px;
}

.tags {
    display: flex;
    flex-wrap: wrap;
    gap: 15px;
}

.actions {
    display: flex;
    gap: 10px;
    margin-top: 15px;
}

button {
    padding: 10px 15px;
    cursor: pointer;
}

button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.results {
    margin-top: 30px;
}

.profile-card {
    padding: 15px;
    margin-bottom: 15px;
    border: 1px solid #ddd;
    border-radius: 10px;
}

.profile-card img {
    width: 120px;
    height: 120px;
    object-fit: cover;
    border-radius: 50%;
}

.error {
    color: red;
}
</style>
