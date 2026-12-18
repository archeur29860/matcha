<script setup lang="ts">
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
type NoticeType = 'error' | 'success';
const goLogin = (notice?: string, type?: NoticeType) => router.replace({ path: '/login', query: { notice, type } })

onMounted(async () => {
  const token = route.query.token

    if (typeof token !== 'string' || !token) {
        goLogin("invalid link", 'error')
    }

    try {
        const response = await fetch('http://localhost:5000/api/auth/verify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token }),
        })

        const data = await response.json()


        if (!response.ok) {
            await goLogin('invalid link or expired.', 'error')
        }
        const message = data?.data ?? 'you are register, now fill your profile.'

       
        await goLogin(message, 'success')
}
  
    catch {
        await goLogin('NETWORK ERROR.', 'error')
    }
})
</script>


<template>
    plifplaf 
</template>