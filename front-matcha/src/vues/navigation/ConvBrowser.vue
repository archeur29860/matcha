
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import ChatWindow from '@/components/chatWindow.vue'
import type { Match, Conversation, Message } from '@/types/conversation'
import { useUserStore } from '@/stores/user'
import { get_chat, get_matches, send_message } from '@/services/api_chat'
import SearchBar from '@/components/searchBarWithOption.vue'
import type { SearchOption } from '@/components/searchBarWithOption.vue'

const conversations = ref<Conversation[]>([])

const messages = ref<Message[]>([])

const userStore = useUserStore()

const activeConversationId = ref<string | null>(null)

const message = ref('')
const loading = ref(false)

const activeConversation = computed(() => 
  conversations.value.find(
    c => c.match.id === activeConversationId.value
  ) ?? null
)

async function get_messages() {
  if (activeConversationId.value != null) {
    const result_chat = await get_chat(activeConversationId.value)

    if (result_chat.success) {
      messages.value = result_chat.data.flat().map((item: any) => ({
        chat_id: item.id,
        from_user_id: item.from_user_id,
        message: item.message,
        sended_at: item.sended_at,
        is_read: item.is_read
      }))
    }
  }
}

// À relier à ton chargement de conversations
async function selectConversation(id: string) {
  activeConversationId.value = id
  await get_messages()
}

async function sendMessage() {
  if (!activeConversationId.value || !message.value.trim()) return

  loading.value = true
  const result = await send_message(activeConversationId.value, userStore.id, message.value)
  loading.value = false
  if (result.success) {
    message.value = ''
  }
  await get_messages()
}

onMounted( async () => {
  const result = await get_matches(userStore.id)

  if (result.success && Array.isArray(result.data)) {
    conversations.value = result.data.flat().map((item: any) => ({
      match: {
        id: item.id,
        low_user_id: item.user_low_id,
        high_user_id: item.user_high_id
      },
      username: item.username,
      main_pic: item.main_pic,
      online: item.is_online,
      unread_count: true
    }))
  } else {
    // notif
    return
  }
})

const searchOptions = computed<SearchOption[]>(() =>
  conversations.value.map((conversation) => ({
    id: conversation.match.id,
    label: conversation.username,
    subtitle: conversation.online ? 'En ligne' : 'Hors ligne',
    image: conversation.main_pic
  }))
)

function handleMatchSelect(option: SearchOption) {
  selectConversation(option.id)
}
</script>

<template>
  <main class="conversations">

    <!-- SIDEBAR -->
    <aside class="conversations__sidebar">

      <header class="conversations__sidebar-header">
        <div>
          <h1>Messages</h1>
          <p>Retrouve tes conversations</p>
        </div>

        <span class="conversations__count">
          {{ conversations.length }}
        </span>
      </header>

      <div class="conversations__search">
        <SearchBar
          :options="searchOptions"
          placeholder="Rechercher un match..."
          @select="handleMatchSelect"
        />
      </div>

      <div class="conversations__list">

        <button
          v-for="conversation in conversations"
          :key="conversation.match.id"
          class="conversation-item"
          :class="{
            'conversation-item--active':
              activeConversationId === conversation.match.id
          }"
          @click="selectConversation(conversation.match.id)"
        >

          <div class="conversation-item__avatar">
            <img
              :src="'http://localhost:5000/api/pictures/' + conversation.main_pic"
              :alt="conversation.username"
            />

            <span
              v-if="conversation.online"
              class="conversation-item__online"
            />
          </div>

          <div class="conversation-item__content">

            <div class="conversation-item__header">
              <h3>{{ conversation.username }}</h3>
              <!-- <span>{{ conversation.last_message_at }}</span> -->
            </div>

            <div class="conversation-item__preview">
              <!-- <p>{{ conversation.last_message }}</p> -->

              <span
                v-if="conversation.unread_count"
                class="conversation-item__unread"
              >
              Nouveaux messages
              </span>
            </div>

          </div>
        </button>

        <div
          v-if="conversations.length === 0"
          class="conversations__empty"
        >
          <span>♡</span>
          <p>Aucune conversation pour le moment</p>
        </div>

      </div>
    </aside>

    <!-- CHAT WINDOW -->
    <ChatWindow
      v-if="activeConversation"
      :username="activeConversation.username"
      :image="activeConversation.main_pic"
      :online="activeConversation.online"
      :messages="messages"
      :current-user-id="userStore.id"
      :message="message"
      :loading="loading"
      @update:message="message = $event"
      @send-message="sendMessage"
    />

    <!-- EMPTY STATE -->
    <section v-else class="chat__welcome">
      <div class="chat__welcome-icon">♡</div>
      <h2>Bienvenue dans tes messages</h2>
      <p>
        Sélectionne une conversation pour commencer à échanger.
      </p>
    </section>

  </main>
</template>

<style scoped>
/* ========================================
   LAYOUT PRINCIPAL
======================================== */

.conversations {
  display: flex;
  width: 100%;
  height: calc(100vh - 100px);
  min-height: 550px;
  overflow: hidden;
  box-sizing: border-box;

  background: #ffffff;
  border: 1px solid #f1e5e5;
  border-radius: 24px;
  box-shadow: 0 10px 30px rgba(60, 30, 40, 0.08);
}

/* ========================================
   SIDEBAR
======================================== */

.conversations__sidebar {
  display: flex;
  flex: 0 0 340px;
  flex-direction: column;

  width: 340px;
  min-width: 0;
  max-width: 340px;
  box-sizing: border-box;

  border-right: 1px solid #f1e5e5;
  background: #fffdfd;
  overflow: visible;
}

/* ========================================
   HEADER
======================================== */

.conversations__sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;

  padding: 25px 20px 18px;
}

.conversations__sidebar-header h1 {
  margin: 0;
  color: #302329;
  font-size: 23px;
  font-weight: 700;
}

.conversations__sidebar-header p {
  margin: 6px 0 0;
  color: #9b858d;
  font-size: 12px;
}

.conversations__count {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  width: 30px;
  height: 30px;

  color: #b85570;
  font-size: 12px;
  font-weight: 700;
  background: #fff1f4;
  border-radius: 50%;
}

/* ========================================
   SEARCH BAR
======================================== */

.conversations__search {
  position: relative;
  z-index: 20;

  display: block;
  flex-shrink: 0;

  width: 100%;
  min-width: 0;
  box-sizing: border-box;

  padding: 0 16px;
  margin: 0 0 18px;
}

/* Conteneur du composant SearchBar */

.conversations__search :deep(.search-bar) {
  position: relative;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
}

/* Wrapper de l'input */

.conversations__search :deep(.search-bar__input-wrapper) {
  display: flex;
  align-items: center;

  width: 100%;
  min-width: 0;
  box-sizing: border-box;

  padding: 11px 13px;

  background: #faf4f5;
  border: 1px solid #f4e9eb;
  border-radius: 12px;

  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.conversations__search :deep(.search-bar__input-wrapper--focused) {
  border-color: #ed9caf;
  box-shadow: 0 0 0 3px rgba(237, 98, 132, 0.08);
}

/* Icône */

.conversations__search :deep(.search-bar__icon) {
  flex-shrink: 0;
  color: #b85570;
  font-size: 21px;
}

/* Input */

.conversations__search :deep(.search-bar__input) {
  flex: 1;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;

  padding: 0 8px;

  border: none;
  outline: none;
  background: transparent;

  color: #302329;
  font-size: 12px;
}

.conversations__search :deep(.search-bar__input::placeholder) {
  color: #ad999f;
}

/* Bouton effacer */

.conversations__search :deep(.search-bar__clear) {
  flex-shrink: 0;

  border: none;
  background: transparent;
  color: #b85570;

  font-size: 20px;
  cursor: pointer;
}

/* Liste des résultats */

.conversations__search :deep(.search-bar__options) {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;

  width: 100%;
  max-width: 100%;
  max-height: 320px;

  box-sizing: border-box;
  overflow-y: auto;
  overflow-x: hidden;

  background: white;
  border: 1px solid #f1e5e5;
  border-radius: 12px;

  box-shadow: 0 8px 25px rgba(60, 30, 40, 0.12);

  z-index: 100;
}

/* Options */

.conversations__search :deep(.search-bar__option) {
  display: flex;
  align-items: center;
  gap: 12px;

  width: 100%;
  min-width: 0;
  box-sizing: border-box;

  padding: 12px;

  border: none;
  border-bottom: 1px solid #f8eeee;

  background: white;
  text-align: left;
  cursor: pointer;

  transition: background 0.2s ease;
}

.conversations__search :deep(.search-bar__option:hover) {
  background: #fff5f7;
}

.conversations__search :deep(.search-bar__option:last-child) {
  border-bottom: none;
}

/* Images */

.conversations__search :deep(.search-bar__option-image),
.conversations__search :deep(.search-bar__option-placeholder) {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  width: 40px;
  height: 40px;

  border-radius: 50%;
  overflow: hidden;

  background: #fff0f3;
  color: #b85570;
}

.conversations__search :deep(.search-bar__option-image img) {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

/* Informations */

.conversations__search :deep(.search-bar__option-content) {
  display: flex;
  flex: 1;
  flex-direction: column;

  min-width: 0;
  gap: 4px;
}

.conversations__search :deep(.search-bar__option-content strong) {
  overflow: hidden;
  color: #302329;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conversations__search :deep(.search-bar__option-content span) {
  color: #9b858d;
  font-size: 11px;
}

.conversations__search :deep(.search-bar__option-arrow) {
  flex-shrink: 0;
  color: #b85570;
}

/* ========================================
   LISTE DES CONVERSATIONS
======================================== */

.conversations__list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
}

.conversation-item {
  display: flex;
  align-items: center;
  gap: 13px;

  width: 100%;
  box-sizing: border-box;
  padding: 15px 18px;

  text-align: left;
  cursor: pointer;

  border: none;
  border-left: 3px solid transparent;
  background: transparent;

  transition: background 0.2s ease;
}

.conversation-item:hover {
  background: #fff5f7;
}

.conversation-item--active {
  background: #fff0f3;
  border-left-color: #ed6284;
}

/* Avatar */

.conversation-item__avatar {
  position: relative;
  flex-shrink: 0;

  width: 49px;
  height: 49px;
}

.conversation-item__avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;

  border-radius: 50%;
  background: #f8eeee;
}

.conversation-item__online {
  position: absolute;
  right: 0;
  bottom: 1px;

  width: 12px;
  height: 12px;

  background: #48c774;
  border: 2px solid white;
  border-radius: 50%;
}

/* Contenu */

.conversation-item__content {
  flex: 1;
  min-width: 0;
}

.conversation-item__header,
.conversation-item__preview {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.conversation-item__header h3 {
  overflow: hidden;
  margin: 0;

  color: #302329;
  font-size: 14px;
  font-weight: 700;

  text-overflow: ellipsis;
  white-space: nowrap;
}

.conversation-item__header span {
  flex-shrink: 0;
  color: #ad999f;
  font-size: 10px;
}

.conversation-item__preview {
  margin-top: 7px;
}

.conversation-item__preview p {
  overflow: hidden;
  margin: 0;

  color: #947f87;
  font-size: 12px;

  text-overflow: ellipsis;
  white-space: nowrap;
}

.conversation-item__unread {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  min-width: 19px;
  height: 19px;
  padding: 0 5px;

  color: white;
  font-size: 10px;
  font-weight: 700;

  background: #ed6284;
  border-radius: 999px;
}

/* ========================================
   EMPTY STATES
======================================== */

.conversations__empty,
.chat__welcome {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;

  text-align: center;
}

.conversations__empty {
  padding: 45px 20px;
}

.conversations__empty span,
.chat__welcome-icon {
  display: flex;
  align-items: center;
  justify-content: center;

  width: 75px;
  height: 75px;
  margin-bottom: 18px;

  color: #ed6284;
  font-size: 35px;

  background: #fff0f3;
  border-radius: 50%;
}

.conversations__empty p,
.chat__welcome p {
  color: #9b858d;
  font-size: 13px;
  line-height: 1.6;
}

/* ========================================
   CHAT
======================================== */

.chat__welcome {
  flex: 1;
  min-width: 0;
  padding: 30px;
}

.chat__welcome h2 {
  margin: 0;
  color: #302329;
  font-size: 21px;
}

/* Le chat prend uniquement l'espace restant */

.conversations > :deep(.chat),
.conversations > :deep(.chat-window) {
  flex: 1;
  min-width: 0;
  width: 0;
}

/* ========================================
   RESPONSIVE
======================================== */

@media (max-width: 750px) {
  .conversations {
    height: calc(100dvh - 80px);
    min-height: 500px;
    border-radius: 18px;
  }

  .conversations__sidebar {
    flex: 1 1 100%;
    width: 100%;
    max-width: 100%;
    min-width: 0;
    border-right: none;
  }

  .conversations:has(.chat) .conversations__sidebar {
    display: none;
  }

  .conversations__search {
    padding: 0 14px;
  }
}
</style>