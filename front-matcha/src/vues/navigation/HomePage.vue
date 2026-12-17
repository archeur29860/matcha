
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';

import ListProfileCard from '@/components/listProfileCard.vue';
import SearchBarWithOption from '@/components/searchBarWithOption.vue';
import type { SearchOption } from '@/components/searchBarWithOption.vue';

import type { ProfileCard as ProfileCardType } from '@/types/profile';
import type { ProfileSearchFilters } from '@/services/api_suggestions';

import {
  get_userProfile_list,
  get_tags
} from '@/services/api_suggestions';

import router from '@/router';

import { useUserStore } from '@/stores/user';
import { useUserProfileStore } from '@/stores/userProfile';
import { handleClickOnProfile } from '@/composable/useNavigation';

// ==================================================
// TYPES
// ==================================================

interface Tag {
  id: number;
  label: string;
}

type SortBy =
  | 'suggestion_score'
  | 'age'
  | 'localisation'
  | 'popularity'
  | 'tags';

// ==================================================
// STORES
// ==================================================

const userStore = useUserStore();
const userProfileStore = useUserProfileStore();

// ==================================================
// PROFILS
// ==================================================

const profiles = ref<ProfileCardType[]>([]);

const hasMore = ref(true);
const nextCursor = ref<string | null>(null);

const loading = ref(false);
const errorMessage = ref('');

// ==================================================
// TAGS
// ==================================================

const availableTags = ref<Tag[]>([]);
const selectedTags = ref<number[]>([]);
const tagsLoading = ref(false);

const tagSearch = ref('');
const showTagSuggestions = ref(false);

// Filtrage dynamique des tags
const filteredTags = computed(() => {
  const search = tagSearch.value
    .trim()
    .toLowerCase();

  return availableTags.value.filter((tag) => {
    const alreadySelected = selectedTags.value.includes(tag.id);

    const matchesSearch =
      search.length === 0 ||
      tag.label.toLowerCase().includes(search);

    return !alreadySelected && matchesSearch;
  });
});

// Récupération des objets tags sélectionnés
const selectedTagObjects = computed(() => {
  return availableTags.value.filter(tag =>
    selectedTags.value.includes(tag.id)
  );
});

// Sélection d'un tag
function selectTag(tag: Tag) {
  if (selectedTags.value.includes(tag.id)) return;

  selectedTags.value.push(tag.id);

  tagSearch.value = '';
  showTagSuggestions.value = false;
}

// Suppression d'un tag
function removeTag(tagId: number) {
  selectedTags.value = selectedTags.value.filter(
    id => id !== tagId
  );
}

// Supprimer tous les tags
function clearSelectedTags() {
  selectedTags.value = [];
}

// ==================================================
// PANNEAU DE FILTRES
// ==================================================

const showFilters = ref(false);

function toggleFilters() {
  showFilters.value = !showFilters.value;
}

const activeFiltersCount = computed(() => {
  let count = 0;

  if (minAge.value !== undefined) count++;
  if (maxAge.value !== undefined) count++;

  if (minPopularity.value !== undefined) count++;
  if (maxPopularity.value !== undefined) count++;

  if (city.value.trim()) count++;
  if (department.value.trim()) count++;

  if (selectedTags.value.length > 0) count++;

  return count;
});

// ==================================================
// FILTRES : ÂGE
// ==================================================

const minAge = ref<number | undefined>(undefined);
const maxAge = ref<number | undefined>(undefined);

// ==================================================
// FILTRES : POPULARITÉ
// ==================================================

const minPopularity = ref<number | undefined>(undefined);
const maxPopularity = ref<number | undefined>(undefined);

// ==================================================
// FILTRES : LOCALISATION
// ==================================================

const city = ref('');
const department = ref('');

// ==================================================
// TRI
// ==================================================

const sortBy = ref<SortBy>('suggestion_score');
const sortOrder = ref<'asc' | 'desc'>('desc');

const sortOptions: { value: SortBy; label: string }[] = [
  {
    value: 'suggestion_score',
    label: 'Suggestions'
  },
  {
    value: 'age',
    label: 'Âge'
  },
  {
    value: 'localisation',
    label: 'Localisation'
  },
  {
    value: 'popularity',
    label: 'Popularité'
  },
  {
    value: 'tags',
    label: 'Tags communs'
  }
];

// ==================================================
// RECHERCHE DE PROFILS
// ==================================================

const searchOptions = computed<SearchOption[]>(() =>
  profiles.value.map((profile) => ({
    id: profile.user_id,
    label: profile.username,
    image: profile.image
  }))
);

function handleProfileSelected(option: SearchOption) {
  userProfileStore.id = option.id;
  router.push(`/profile/${option.id}/`);
}

// ==================================================
// CONSTRUCTION DES FILTRES
// ==================================================

function getSearchFilters(): ProfileSearchFilters {
  return {
    min_age: minAge.value,
    max_age: maxAge.value,

    min_popularity: minPopularity.value,
    max_popularity: maxPopularity.value,

    city: city.value.trim() || undefined,
    department: department.value.trim() || undefined,

    tags: selectedTags.value.length > 0
      ? [...selectedTags.value]
      : undefined,

    sort_by: sortBy.value,
    order: sortOrder.value
  };
}

// ==================================================
// VALIDATION DES FILTRES
// ==================================================

function validateFilters(): boolean {
  errorMessage.value = '';

  if (
    minAge.value !== undefined &&
    (minAge.value < 18 || minAge.value > 120)
  ) {
    errorMessage.value =
      "L'âge minimum doit être compris entre 18 et 120.";

    return false;
  }

  if (
    maxAge.value !== undefined &&
    (maxAge.value < 18 || maxAge.value > 120)
  ) {
    errorMessage.value =
      "L'âge maximum doit être compris entre 18 et 120.";

    return false;
  }

  if (
    minAge.value !== undefined &&
    maxAge.value !== undefined &&
    minAge.value > maxAge.value
  ) {
    errorMessage.value =
      "L'âge minimum ne peut pas dépasser l'âge maximum.";

    return false;
  }

  if (
    minPopularity.value !== undefined &&
    minPopularity.value < 0
  ) {
    errorMessage.value =
      'La popularité minimum doit être positive.';

    return false;
  }

  if (
    maxPopularity.value !== undefined &&
    maxPopularity.value < 0
  ) {
    errorMessage.value =
      'La popularité maximum doit être positive.';

    return false;
  }

  if (
    minPopularity.value !== undefined &&
    maxPopularity.value !== undefined &&
    minPopularity.value > maxPopularity.value
  ) {
    errorMessage.value =
      'La popularité minimum ne peut pas dépasser le maximum.';

    return false;
  }

  return true;
}

// ==================================================
// RÉCUPÉRATION DES TAGS
// ==================================================

async function fetchTags() {
  tagsLoading.value = true;

  try {
    const result = await get_tags();

    const tags = result

    if (!Array.isArray(tags)) {
      throw new Error('Format de réponse des tags invalide.');
    }

    availableTags.value = tags.map((tag: any) => ({
      id: Number(tag.id),
      label: String(tag.label)
    }));

  } catch (error) {
    console.error(
      'Erreur lors du chargement des tags :',
      error
    );
  } finally {
    tagsLoading.value = false;
  }
}

// ==================================================
// RÉCUPÉRATION DES PROFILS
// ==================================================

async function fetchProfiles(reset = false) {
  if (loading.value) return;

  if (!reset && !hasMore.value) return;

  if (!userStore.id) {
    errorMessage.value = 'Utilisateur non connecté.';
    return;
  }

  loading.value = true;
  errorMessage.value = '';

  try {
    const result = await get_userProfile_list(
      userStore.id,
      20,
      reset ? null : nextCursor.value,
      getSearchFilters()
    );

    if (result?.success === false) {
      throw new Error(
        result.error?.message ||
        'Erreur lors de la récupération des profils.'
      );
    }

    const responseData = result?.data ?? result;

    if (
      !responseData ||
      !Array.isArray(responseData.profiles)
    ) {
      throw new Error('Format de réponse des profils invalide.');
    }

    const newProfiles: ProfileCardType[] =
      responseData.profiles;

    if (reset) {
      profiles.value = newProfiles;
    } else {
      const existingIds = new Set(
        profiles.value.map(profile => profile.user_id)
      );

      profiles.value.push(
        ...newProfiles.filter(
          profile => !existingIds.has(profile.user_id)
        )
      );
    }

    hasMore.value = Boolean(responseData.has_more);
    nextCursor.value = responseData.next_cursor ?? null;

  } catch (error) {
    console.error(
      'Erreur lors du chargement des profils :',
      error
    );

    errorMessage.value =
      error instanceof Error
        ? error.message
        : 'Une erreur est survenue lors du chargement des profils.';

  } finally {
    loading.value = false;
  }
}

// ==================================================
// APPLICATION DES FILTRES
// ==================================================

async function applyFilters() {
  if (loading.value) return;

  if (!validateFilters()) return;

  profiles.value = [];
  nextCursor.value = null;
  hasMore.value = true;

  await fetchProfiles(true);
}

// ==================================================
// RÉINITIALISATION DES FILTRES
// ==================================================

async function resetFilters() {
  if (loading.value) return;

  minAge.value = undefined;
  maxAge.value = undefined;

  minPopularity.value = undefined;
  maxPopularity.value = undefined;

  city.value = '';
  department.value = '';

  selectedTags.value = [];
  tagSearch.value = '';
  showTagSuggestions.value = false;

  sortBy.value = 'suggestion_score';
  sortOrder.value = 'desc';

  await applyFilters();
}

// ==================================================
// NAVIGATION
// ==================================================

function handleLike(user_id: string) {
  // À connecter à ton service d'interaction.
  console.log('Like du profil :', user_id);
}

// ==================================================
// CHARGEMENT SUPPLÉMENTAIRE
// ==================================================

async function loadMoreProfiles() {
  await fetchProfiles(false);
}

// ==================================================
// INITIALISATION
// ==================================================

onMounted(async () => {
  await Promise.all([
    fetchTags(),
    fetchProfiles(true)
  ]);
});
</script>

<template>
  <div class="profile-page">

    <!-- TITRE -->
    <div class="title-container">
      <h1 class="title">Connectez vous !</h1>
    </div>

    <!-- RECHERCHE ET FILTRES -->
    <header class="search-header">
      <div class="search-container">

        <SearchBarWithOption
          :options="searchOptions"
          placeholder="Rechercher un utilisateur..."
          @select="handleProfileSelected"
        />

        <!-- PANNEAU DE FILTRES -->
        <section class="filter-panel">

          <button
            class="filter-toggle"
            type="button"
            @click="toggleFilters"
            :aria-expanded="showFilters"
            aria-controls="filter-content"
          >
            <div class="filter-toggle-left">

              <span class="filter-icon">
                <svg
                  viewBox="0 0 24 24"
                  width="21"
                  height="21"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                >
                  <path d="M4 7h16M7 12h10M10 17h4" />
                </svg>
              </span>

              <div class="filter-toggle-text">
                <strong>Filtres et tri</strong>
                <span>Personnalisez les profils affichés</span>
              </div>

              <span
                v-if="activeFiltersCount > 0"
                class="filter-count"
              >
                {{ activeFiltersCount }}
              </span>

            </div>

            <span
              class="filter-chevron"
              :class="{ 'is-open': showFilters }"
            >
              ⌄
            </span>
          </button>

          <!-- CONTENU DES FILTRES -->
          <div
            v-if="showFilters"
            id="filter-content"
            class="filter-content"
          >

            <!-- TRI -->
            <div class="filter-section">
              <div class="section-heading">
                <h3>Ordre d'affichage</h3>
                <p>Choisissez comment classer les profils.</p>
              </div>

              <div class="filter-grid">

                <div class="filter-group">
                  <label for="sort-by">Trier par</label>

                  <select
                    id="sort-by"
                    v-model="sortBy"
                    class="filter-input"
                  >
                    <option
                      v-for="option in sortOptions"
                      :key="option.value"
                      :value="option.value"
                    >
                      {{ option.label }}
                    </option>
                  </select>
                </div>

                <div class="filter-group">
                  <label for="sort-order">Ordre</label>

                  <select
                    id="sort-order"
                    v-model="sortOrder"
                    class="filter-input"
                  >
                    <option value="desc">Décroissant</option>
                    <option value="asc">Croissant</option>
                  </select>
                </div>

              </div>
            </div>

            <div class="filter-divider"></div>

            <!-- ÂGE -->
            <div class="filter-section">
              <div class="section-heading">
                <h3>Âge</h3>
                <p>Définissez une tranche d'âge.</p>
              </div>

              <div class="filter-grid">

                <div class="filter-group">
                  <label for="min-age">Âge minimum</label>

                  <input
                    id="min-age"
                    v-model.number="minAge"
                    type="number"
                    min="18"
                    max="120"
                    placeholder="Ex : 20"
                    class="filter-input"
                  />
                </div>

                <div class="filter-group">
                  <label for="max-age">Âge maximum</label>

                  <input
                    id="max-age"
                    v-model.number="maxAge"
                    type="number"
                    min="18"
                    max="120"
                    placeholder="Ex : 35"
                    class="filter-input"
                  />
                </div>

              </div>
            </div>

            <div class="filter-divider"></div>

            <!-- POPULARITÉ -->
            <div class="filter-section">
              <div class="section-heading">
                <h3>Popularité</h3>
                <p>Filtrez selon le score de popularité.</p>
              </div>

              <div class="filter-grid">

                <div class="filter-group">
                  <label for="min-popularity">Minimum</label>

                  <input
                    id="min-popularity"
                    v-model.number="minPopularity"
                    type="number"
                    min="0"
                    placeholder="Minimum"
                    class="filter-input"
                  />
                </div>

                <div class="filter-group">
                  <label for="max-popularity">Maximum</label>

                  <input
                    id="max-popularity"
                    v-model.number="maxPopularity"
                    type="number"
                    min="0"
                    placeholder="Maximum"
                    class="filter-input"
                  />
                </div>

              </div>
            </div>

            <div class="filter-divider"></div>

            <!-- LOCALISATION -->
            <div class="filter-section">
              <div class="section-heading">
                <h3>Localisation</h3>
                <p>Recherchez des profils dans une zone géographique.</p>
              </div>

              <div class="filter-grid">

                <div class="filter-group">
                  <label for="city">Ville</label>

                  <input
                    id="city"
                    v-model="city"
                    type="text"
                    placeholder="Ex : Lyon"
                    class="filter-input"
                  />
                </div>

                <div class="filter-group">
                  <label for="department">Département</label>

                  <input
                    id="department"
                    v-model="department"
                    type="text"
                    placeholder="Ex : Rhône"
                    class="filter-input"
                  />
                </div>

              </div>
            </div>

            <div class="filter-divider"></div>

            <!-- TAGS -->
            <div class="filter-section">

              <div class="section-heading">
                <h3>Centres d'intérêt</h3>
                <p>
                  Recherchez et sélectionnez vos centres d'intérêt.
                </p>
              </div>

              <!-- RECHERCHE DE TAGS -->
              <div class="tag-search-wrapper">

                <div class="tag-search-input-wrapper">

                  <span class="tag-search-icon">
                    <svg
                      viewBox="0 0 24 24"
                      width="19"
                      height="19"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="2"
                      stroke-linecap="round"
                    >
                      <circle cx="11" cy="11" r="7" />
                      <path d="m16 16 4 4" />
                    </svg>
                  </span>

                  <input
                    v-model="tagSearch"
                    type="text"
                    class="filter-input tag-search-input"
                    placeholder="Rechercher un centre d'intérêt..."
                    autocomplete="off"
                    @focus="showTagSuggestions = true"
                    @input="showTagSuggestions = true"
                    @keydown.escape="showTagSuggestions = false"
                    @keydown.enter.prevent="
                      filteredTags[0] && selectTag(filteredTags[0])
                    "
                  />

                  <button
                    v-if="tagSearch"
                    type="button"
                    class="clear-tag-search"
                    aria-label="Effacer la recherche"
                    @click="
                      tagSearch = '';
                      showTagSuggestions = true
                    "
                  >
                    ×
                  </button>

                </div>

                <!-- LISTE DES SUGGESTIONS -->
                <div
                  v-if="
                    showTagSuggestions &&
                    tagSearch.trim().length > 0
                  "
                  class="tag-suggestions"
                >

                  <div
                    v-if="tagsLoading"
                    class="tag-suggestion-empty"
                  >
                    Chargement des tags...
                  </div>

                  <template v-else>

                    <button
                      v-for="tag in filteredTags"
                      :key="tag.id"
                      type="button"
                      class="tag-suggestion"
                      @mousedown.prevent="selectTag(tag)"
                    >
                      <span>{{ tag.label }}</span>
                      <span class="tag-add-icon">+</span>
                    </button>

                    <div
                      v-if="filteredTags.length === 0"
                      class="tag-suggestion-empty"
                    >
                      Aucun tag trouvé.
                    </div>

                  </template>

                </div>

              </div>

              <!-- TAGS SÉLECTIONNÉS -->
              <div class="selected-tags-section">

                <div class="selected-tags-heading">
                  <span>Tags sélectionnés</span>

                  <span class="selected-tags-count">
                    {{ selectedTags.length }}
                  </span>
                </div>

                <div
                  v-if="selectedTagObjects.length > 0"
                  class="selected-tags"
                >

                  <button
                    v-for="tag in selectedTagObjects"
                    :key="tag.id"
                    type="button"
                    class="selected-tag-chip"
                    @click="removeTag(tag.id)"
                    :aria-label="`Supprimer ${tag.label}`"
                    :title="`Supprimer ${tag.label}`"
                  >
                    <span>{{ tag.label }}</span>
                    <span class="chip-remove">×</span>
                  </button>

                </div>

                <p
                  v-else
                  class="no-selected-tags"
                >
                  Aucun centre d'intérêt sélectionné.
                </p>

                <button
                  v-if="selectedTags.length > 0"
                  type="button"
                  class="clear-all-tags"
                  @click="clearSelectedTags"
                >
                  Tout supprimer
                </button>

              </div>

            </div>

            <!-- ACTIONS -->
            <div class="filter-actions">

              <button
                type="button"
                class="reset-button"
                @click="resetFilters"
                :disabled="loading"
              >
                Réinitialiser
              </button>

              <button
                type="button"
                class="apply-button"
                @click="applyFilters"
                :disabled="loading"
              >
                {{
                  loading
                    ? 'Chargement...'
                    : 'Appliquer les filtres'
                }}
              </button>

            </div>

          </div>
        </section>
      </div>
    </header>

    <!-- ERREURS -->
    <div
      v-if="errorMessage"
      class="error-container"
      role="alert"
    >
      <p>{{ errorMessage }}</p>

      <button
        class="retry-button"
        type="button"
        @click="fetchProfiles(true)"
        :disabled="loading"
      >
        Réessayer
      </button>
    </div>

    <!-- LISTE DES PROFILS -->
    <main class="profile-content">

      <ListProfileCard
        :profiles="profiles"
        :has-more="hasMore"
        :loading="loading"
        @load-more="loadMoreProfiles"
        @like="handleLike"
        @click-on-profile="handleClickOnProfile"
      />

    </main>
  </div>
</template>

<style scoped>
/* TITRE */
.title-container {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;
}

.title {
  margin: 0;
  text-align: center;
  color: #e86f8d;
}

/* PAGE */
.profile-page {
  position: relative;
  width: 100%;
  min-height: 100vh;
  box-sizing: border-box;
  isolation: isolate;

  --search-max-width: 680px;
  --search-padding-x: 16px;
}

/* BARRE DE RECHERCHE */
.search-header {
  position: sticky;
  top: 0;
  z-index: 1000;

  width: 100%;
  margin: 0;
  padding: 16px var(--search-padding-x) 32px;
  box-sizing: border-box;

  display: flex;
  justify-content: center;
  align-items: flex-start;

  background: linear-gradient(
    to bottom,
    rgba(255, 255, 255, 1) 0%,
    rgba(255, 255, 255, 0.96) 30%,
    rgba(255, 255, 255, 0.75) 55%,
    rgba(255, 255, 255, 0.35) 78%,
    rgba(255, 255, 255, 0) 100%
  );

  pointer-events: none;
}

.search-container {
  width: 100%;
  max-width: var(--search-max-width);
  min-width: 0;
  margin: 0 auto;

  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;

  pointer-events: auto;
}

.search-container > * {
  width: 100%;
  min-width: 0;
}

/* PANNEAU DE FILTRES */
.filter-panel {
  width: 100%;
  box-sizing: border-box;

  background: rgba(255, 255, 255, 0.97);
  border: 1px solid #f1d4dc;
  border-radius: 14px;

  box-shadow: 0 3px 12px rgba(100, 50, 65, 0.05);

  overflow: hidden;
}

.filter-toggle {
  width: 100%;
  min-height: 66px;
  padding: 12px 16px;

  display: flex;
  align-items: center;
  justify-content: space-between;

  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
}

.filter-toggle-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.filter-icon {
  width: 38px;
  height: 38px;
  flex-shrink: 0;

  display: flex;
  align-items: center;
  justify-content: center;

  border-radius: 11px;
  background: #fce8ee;
  color: #d65e7e;
}

.filter-toggle-text {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.filter-toggle-text strong {
  color: #68414c;
  font-size: 14px;
}

.filter-toggle-text span {
  color: #9b7882;
  font-size: 12px;
}

.filter-count {
  min-width: 22px;
  height: 22px;
  padding: 0 6px;
  box-sizing: border-box;

  display: flex;
  align-items: center;
  justify-content: center;

  border-radius: 20px;
  background: #e86f8d;
  color: white;

  font-size: 12px;
  font-weight: 700;
}

.filter-chevron {
  color: #c45c78;
  font-size: 22px;
  transition: transform 0.2s ease;
}

.filter-chevron.is-open {
  transform: rotate(180deg);
}

/* CONTENU DES FILTRES */
.filter-content {
  max-height: 65vh;
  overflow-y: auto;
  overscroll-behavior: contain;

  padding: 4px 18px 18px;
  border-top: 1px solid #f5e5e9;

  scrollbar-width: thin;
  scrollbar-color: #e8a0b2 #fff1f4;
}

/* Barre de défilement Chrome, Edge et Safari */
.filter-content::-webkit-scrollbar {
  width: 7px;
}

.filter-content::-webkit-scrollbar-track {
  background: #fff1f4;
  border-radius: 10px;
}

.filter-content::-webkit-scrollbar-thumb {
  background: #e8a0b2;
  border-radius: 10px;
}

.filter-content::-webkit-scrollbar-thumb:hover {
  background: #d95778;
}

.filter-section {
  padding: 16px 0;
}

.section-heading {
  margin-bottom: 12px;
}

.section-heading h3 {
  margin: 0;
  color: #76505b;
  font-size: 14px;
  font-weight: 700;
}

.section-heading p {
  margin: 4px 0 0;
  color: #a48b93;
  font-size: 12px;
}

.filter-divider {
  height: 1px;
  background: #f5e5e9;
}

/* CHAMPS */
.filter-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.filter-group {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.filter-group label {
  color: #76505b;
  font-size: 12px;
  font-weight: 600;
}

.filter-input {
  width: 100%;
  min-width: 0;
  min-height: 39px;
  padding: 9px 11px;
  box-sizing: border-box;

  border: 1px solid #efb6c4;
  border-radius: 8px;

  background: #fff;
  color: #68414c;

  font-family: inherit;
  font-size: 13px;
  outline: none;

  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.filter-input:focus {
  border-color: #e86f8d;
  box-shadow: 0 0 0 3px rgba(232, 111, 141, 0.1);
}

/* RECHERCHE DE TAGS */
.tag-search-wrapper {
  position: relative;
  width: 100%;
}

.tag-search-input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.tag-search-icon {
  position: absolute;
  left: 12px;
  display: flex;
  align-items: center;
  color: #c47b8e;
  pointer-events: none;
}

.tag-search-input {
  padding-left: 40px;
  padding-right: 38px;
}

.clear-tag-search {
  position: absolute;
  right: 10px;
  width: 25px;
  height: 25px;

  border: none;
  border-radius: 50%;

  background: #fce8ee;
  color: #c45c78;

  font-size: 19px;
  cursor: pointer;
}

/* SUGGESTIONS */
.tag-suggestions {
  position: absolute;
  top: calc(100% + 5px);
  left: 0;
  right: 0;
  z-index: 100;

  max-height: 190px;
  overflow-y: auto;

  border: 1px solid #efd0d9;
  border-radius: 10px;

  background: white;
  box-shadow: 0 5px 15px rgba(100, 50, 65, 0.12);
}

.tag-suggestion {
  width: 100%;
  padding: 11px 14px;

  display: flex;
  align-items: center;
  justify-content: space-between;

  border: none;
  border-bottom: 1px solid #f8edf0;

  background: white;
  color: #76505b;

  text-align: left;
  font-size: 13px;

  cursor: pointer;
}

.tag-suggestion:hover {
  background: #fff1f4;
  color: #d95778;
}

.tag-add-icon {
  color: #e86f8d;
  font-size: 19px;
  font-weight: 600;
}

.tag-suggestion-empty {
  padding: 14px;
  color: #a48b93;
  font-size: 12px;
  text-align: center;
}

/* CHIPS SÉLECTIONNÉES */
.selected-tags-section {
  margin-top: 16px;
}

.selected-tags-heading {
  display: flex;
  align-items: center;
  gap: 8px;

  margin-bottom: 10px;

  color: #76505b;
  font-size: 12px;
  font-weight: 600;
}

.selected-tags-count {
  min-width: 20px;
  height: 20px;

  display: flex;
  align-items: center;
  justify-content: center;

  border-radius: 50%;
  background: #fce8ee;
  color: #d95778;

  font-size: 11px;
}

.selected-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.selected-tag-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;

  padding: 7px 10px;

  border: 1px solid #edb4c3;
  border-radius: 20px;

  background: #fce8ee;
  color: #bd4d6c;

  font-family: inherit;
  font-size: 12px;
  font-weight: 600;

  cursor: pointer;
  transition: all 0.2s ease;
}

.selected-tag-chip:hover {
  background: #f8d5df;
  border-color: #df7893;
}

.chip-remove {
  font-size: 17px;
  line-height: 12px;
}

.no-selected-tags {
  margin: 0;
  color: #a48b93;
  font-size: 12px;
}

.clear-all-tags {
  margin-top: 10px;
  padding: 0;

  border: none;
  background: transparent;

  color: #c45c78;
  font-size: 12px;
  text-decoration: underline;

  cursor: pointer;
}

/* ACTIONS */
.filter-actions {
  position: sticky;
  bottom: -18px;
  z-index: 5;

  display: flex;
  justify-content: flex-end;
  gap: 10px;

  margin: 0 -18px -18px;
  padding: 14px 18px 18px;

  background: rgba(255, 255, 255, 0.98);
  border-top: 1px solid #f5e5e9;
}

.apply-button,
.reset-button,
.retry-button {
  min-height: 38px;
  padding: 8px 16px;

  border-radius: 8px;

  font-family: inherit;
  font-size: 12px;
  font-weight: 600;

  cursor: pointer;
  transition: background 0.2s ease, opacity 0.2s ease;
}

.apply-button {
  border: none;
  background: #e86f8d;
  color: white;
}

.apply-button:hover {
  background: #d95778;
}

.reset-button {
  border: 1px solid #efb6c4;
  background: white;
  color: #c45c78;
}

.reset-button:hover {
  background: #fce8ee;
}

.apply-button:disabled,
.reset-button:disabled,
.retry-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ERREURS */
.error-container {
  width: calc(100% - 32px);
  max-width: var(--search-max-width);
  margin: 0 auto 20px;
  padding: 14px;

  box-sizing: border-box;

  border: 1px solid #e8a0a0;
  border-radius: 10px;

  background: #fff4f4;
  color: #a83232;

  text-align: center;
}

.error-container p {
  margin: 0 0 10px;
  font-size: 14px;
}

.retry-button {
  border: none;
  background: #e86f8d;
  color: #fff;
}

/* LISTE DES PROFILS */
.profile-content {
  position: relative;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
}

/* TABLETTES */
@media (max-width: 768px) {
  .profile-page {
    --search-padding-x: 16px;
  }

  .search-header {
    padding-top: 14px;
    padding-bottom: 28px;
  }

  .filter-content {
    max-height: 60vh;
  }
}

/* MOBILES */
@media (max-width: 480px) {
  .profile-page {
    --search-padding-x: 12px;
  }

  .search-header {
    padding-top: 10px;
    padding-bottom: 24px;
  }

  .filter-grid {
    gap: 9px;
  }

  .filter-content {
    max-height: 55vh;
    padding: 4px 12px 14px;
  }

  .filter-actions {
    bottom: -14px;
    margin: 0 -12px -14px;
    padding: 12px;
    flex-direction: column-reverse;
  }

  .apply-button,
  .reset-button {
    width: 100%;
  }
}

@media (max-width: 360px) {
  .profile-page {
    --search-padding-x: 8px;
  }

  .filter-toggle {
    padding: 10px;
  }

  .filter-toggle-left {
    gap: 8px;
  }

  .filter-toggle-text span {
    font-size: 11px;
  }
}
</style>
