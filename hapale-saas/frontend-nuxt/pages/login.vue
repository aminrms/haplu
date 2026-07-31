<template>
  <div class="max-w-md mx-auto px-4 py-16">
    <div class="border rounded-xl p-6">
      <h2 class="text-xl font-bold text-center mb-6">Login</h2>
      <form @submit.prevent="handleLogin" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1">Email</label>
          <input v-model="email" type="email" placeholder="you@example.com"
            class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800" />
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">Password</label>
          <input v-model="password" type="password" placeholder="Password"
            class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800" />
        </div>
        <button type="submit" class="w-full py-2 rounded-lg font-semibold transition"
          :class="loading ? 'bg-gray-400 cursor-not-allowed' : 'bg-blue-600 text-white hover:bg-blue-700'"
          :disabled="loading">
          {{ loading ? 'Logging in...' : 'Login' }}
        </button>
        <p v-if="error" class="text-sm text-center text-red-600">{{ error }}</p>
      </form>
    </div>
  </div>
</template>

<script setup>
const email = ref(''); const password = ref(''); const loading = ref(false); const error = ref('')
async function handleLogin() {
  loading.value = true; error.value = ''
  try {
    const config = useRuntimeConfig()
    const res = await $fetch('/api/v1/auth/login/', { baseURL: config.public.apiBaseUrl, method: 'POST', body: { email: email.value, password: password.value } })
    useAuthStore().setToken(res.token); navigateTo('/dashboard')
  } catch { error.value = 'Invalid credentials.' }
  finally { loading.value = false }
}
</script>
