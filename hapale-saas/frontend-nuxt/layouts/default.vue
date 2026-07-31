<template>
  <div class="min-h-screen bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100">
    <header class="border-b border-gray-200 dark:border-gray-800">
      <div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
        <nav class="flex items-center gap-6">
          <NuxtLink to="/" class="font-bold text-lg">Bot Commerce</NuxtLink>
          <NuxtLink to="/plugins" class="hover:text-blue-600">Plugins</NuxtLink>
          <NuxtLink to="/pricing" class="hover:text-blue-600">Pricing</NuxtLink>
        </nav>
        <div>
          <NuxtLink to="/login" class="px-4 py-2 rounded bg-blue-600 text-white hover:bg-blue-700">Login</NuxtLink>
        </div>
      </div>
    </header>
    <main class="min-h-[calc(100vh-64px)]">
      <slot />
    </main>
    <footer class="border-t border-gray-200 dark:border-gray-800 py-8">
      <div class="max-w-6xl mx-auto px-4 flex items-center justify-between text-sm text-gray-500">
        <p>&copy; {{ new Date().getFullYear() }} Hapale.ir</p>
        <div class="flex gap-4">
          <NuxtLink to="/pricing" class="hover:text-blue-600">Pricing</NuxtLink>
          <NuxtLink to="/plugins" class="hover:text-blue-600">Plugins</NuxtLink>
          <NuxtLink to="/" class="hover:text-blue-600">Home</NuxtLink>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
</script>