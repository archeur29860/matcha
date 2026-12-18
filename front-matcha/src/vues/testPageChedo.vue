<script setup lang="ts">
import { ref } from 'vue';
import { getAuthHeaders } from '@/services/api_authenticate';

const emit = defineEmits<{
  uploaded: [picture: any]
}>();

const file = ref<File | null>(null);
const loading = ref(false);
const message = ref('');

async function uploadFile() {
  if (!file.value) {
    message.value = 'Sélectionne une image.';
    return;
  }

  const formData = new FormData();
  formData.append('file', file.value);

  loading.value = true;
  message.value = '';

  try {
    const headers = getAuthHeaders();
    delete headers['Content-Type'];

    const response = await fetch('http://localhost:5000/api/pictures/', {
      method: 'POST',
      headers,
      body: formData
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.error?.message ?? 'Erreur lors de l’upload.');
    }

    message.value = 'Image envoyée avec succès.';
    emit('uploaded', result.data);

    file.value = null;
  } catch (error) {
    message.value = error instanceof Error ? error.message : String(error);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="picture-upload">
    <input
      type="file"
      accept="image/*"
      @change="file = ($event.target as HTMLInputElement).files?.[0] ?? null"
    />

    <button
      type="button"
      :disabled="loading || !file"
      @click="uploadFile"
    >
      {{ loading ? 'Envoi...' : 'Ajouter une photo' }}
    </button>

    <p v-if="message">{{ message }}</p>
  </div>
</template>

<style scoped>
.picture-upload {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.picture-upload button {
  padding: 8px 14px;
  border: none;
  border-radius: 8px;
  background: #b85570;
  color: white;
  cursor: pointer;
}

.picture-upload button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.picture-upload p {
  width: 100%;
  margin: 0;
  font-size: 13px;
}
</style>