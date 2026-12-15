
<script setup lang="ts">
import type { Message } from '@/types/conversation';

const props = defineProps<{
  username: string
  image: string
  online: boolean
  messages: Message[]
  currentUserId: string
  message: string
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'update:message', value: string): void
  (e: 'send-message'): void
}>()

function isMine(msg: Message) {
  return msg.from_user_id === props.currentUserId
}
</script>

<template>
  <section class="chat">

    <!-- HEADER -->
    <header class="chat__header">
      <div class="chat__user">
        <div class="chat__avatar">
          <img :src="'http://localhost:5000/api/pictures/' + image" :alt="username" />

          <span v-if="online" class="chat__online" />
        </div>

        <div>
          <h2>{{ username }}</h2>
          <p>{{ online ? 'En ligne' : 'Hors ligne' }}</p>
        </div>
      </div>

      <button class="chat__more" title="Options">
        ⋯
      </button>
    </header>

    <!-- MESSAGES -->
    <div class="chat__messages">

      <div v-if="messages.length === 0" class="chat__empty">
        <span>♡</span>
        <p>Débutez votre conversation !</p>
      </div>

      <div
        v-for="msg in messages"
        :key="msg.from_user_id"
        class="message"
        :class="{
          'message--mine': isMine(msg),
          'message--received': !isMine(msg)
        }"
      >
        <div class="message__bubble">
          <p>{{ msg.message }}</p>
          <span>{{ msg.sended_at }}</span>
        </div>
      </div>

    </div>

    <!-- COMPOSER -->
    <form
      class="chat__composer"
      @submit.prevent="emit('send-message')"
    >
      <input
        :value="message"
        type="text"
        placeholder="Écris ton message..."
        @input="emit('update:message', ($event.target as HTMLInputElement).value)"
      />

      <button
        type="submit"
        class="chat__send"
        :disabled="loading || !message.trim()"
      >
        ➤
      </button>
    </form>

  </section>
</template>

<style scoped>
.chat {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: #ffffff;
}

/* HEADER */

.chat__header {
  display: flex;
  align-items: center;
  justify-content: space-between;

  min-height: 85px;
  padding: 15px 25px;

  border-bottom: 1px solid #f1e5e5;
}

.chat__user {
  display: flex;
  align-items: center;
  gap: 13px;
}

.chat__user h2 {
  margin: 0;
  color: #302329;
  font-size: 16px;
  font-weight: 700;
}

.chat__user p {
  margin: 5px 0 0;
  color: #48b879;
  font-size: 11px;
}

.chat__avatar {
  position: relative;
  width: 49px;
  height: 49px;
  flex-shrink: 0;
}

.chat__avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
  background: #f8eeee;
}

.chat__online {
  position: absolute;
  right: 0;
  bottom: 1px;

  width: 12px;
  height: 12px;

  background: #48c774;
  border: 2px solid #ffffff;
  border-radius: 50%;
}

.chat__more {
  width: 38px;
  height: 38px;

  color: #b85570;
  font-size: 23px;

  cursor: pointer;
  background: #fff1f4;
  border: none;
  border-radius: 50%;
}

/* MESSAGES */

.chat__messages {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 15px;

  padding: 25px;
  overflow-y: auto;

  background:
    radial-gradient(#f9eff1 0.7px, transparent 0.7px);
  background-size: 20px 20px;
}

.message {
  display: flex;
  width: 100%;
}

.message--mine {
  justify-content: flex-end;
}

.message--received {
  justify-content: flex-start;
}

.message__bubble {
  max-width: 65%;
  padding: 12px 15px;

  border-radius: 17px;
  box-shadow: 0 3px 10px rgba(60, 30, 40, 0.05);
}

.message--mine .message__bubble {
  color: #ffffff;
  background: linear-gradient(135deg, #f48ba4, #e95f80);
  border-bottom-right-radius: 5px;
}

.message--received .message__bubble {
  color: #66565c;
  background: #ffffff;
  border: 1px solid #f1e5e5;
  border-bottom-left-radius: 5px;
}

.message__bubble p {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.message__bubble span {
  display: block;
  margin-top: 6px;
  font-size: 9px;
  text-align: right;
  opacity: 0.7;
}

/* COMPOSER */

.chat__composer {
  display: flex;
  align-items: center;
  gap: 12px;

  padding: 18px 22px;

  border-top: 1px solid #f1e5e5;
  background: #ffffff;
}

.chat__composer input {
  flex: 1;
  min-width: 0;
  padding: 14px 17px;

  color: #302329;
  font-size: 13px;

  background: #faf4f5;
  border: 1px solid #f1e5e5;
  border-radius: 999px;
  outline: none;
}

.chat__composer input:focus {
  border-color: #ed91a7;
}

.chat__send {
  display: flex;
  align-items: center;
  justify-content: center;

  width: 46px;
  height: 46px;
  flex-shrink: 0;

  color: #ffffff;
  font-size: 19px;

  cursor: pointer;
  border: none;
  border-radius: 50%;

  background: linear-gradient(135deg, #f48ba4, #e95f80);
  box-shadow: 0 7px 18px rgba(233, 95, 128, 0.25);
}

.chat__send:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

/* EMPTY */

.chat__empty {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.chat__empty span {
  display: flex;
  align-items: center;
  justify-content: center;

  width: 75px;
  height: 75px;

  color: #ed6284;
  font-size: 35px;
  background: #fff0f3;
  border-radius: 50%;
}

.chat__empty p {
  color: #9b858d;
  font-size: 13px;
}

@media (max-width: 750px) {
  .chat__header {
    padding: 12px 16px;
  }

  .chat__messages {
    padding: 18px 12px;
  }

  .message__bubble {
    max-width: 85%;
  }

  .chat__composer {
    padding: 12px;
  }
}
</style>
