<template>
  <section class="py-20">
    <div class="max-w-6xl mx-auto px-4">
      <h2 class="text-3xl font-bold text-center mb-4">Plugins Developed by Our Team</h2>
      <p class="text-center text-gray-500 mb-12 max-w-2xl mx-auto">
        A curated collection of tools built to supercharge your bot commerce workflow
      </p>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        <div
          v-for="(plugin, index) in plugins"
          :key="plugin.id"
          class="border border-gray-200 dark:border-gray-700 rounded-xl p-6 hover:shadow-lg transition cursor-pointer group"
          :style="{ animationDelay: `${index * 0.1}s` }"
        >
          <div class="flex items-center justify-between mb-4">
            <span class="text-3xl">{{ plugin.icon }}</span>
            <span class="text-xs font-medium px-2 py-1 rounded-full"
              :class="plugin.plan === 'Free' ? 'bg-gray-100 text-gray-700' : 'bg-blue-100 text-blue-700'">
              {{ plugin.plan }}
            </span>
          </div>

          <h3 class="text-xl font-bold mb-2 group-hover:text-blue-600 transition">
            {{ plugin.name }}
          </h3>
          <p class="text-sm text-gray-500 mb-4 line-clamp-2">{{ plugin.description }}</p>

          <div class="flex flex-wrap gap-2">
            <span v-for="tag in plugin.tags" :key="tag"
              class="text-xs px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300">
              {{ tag }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
const plugins = ref([
  {
    id: 1,
    name: 'WooCommerce Bot Bridge',
    icon: '\u{1F6D2}',
    description: 'Seamlessly connect your WooCommerce store to Telegram, Bale, Eitaa, and Rubika bots for real-time order management.',
    plan: 'Pro',
    tags: ['WooCommerce', 'Multi-Platform', 'Real-time'],
  },
  {
    id: 2,
    name: 'AI Support Assistant',
    icon: '\u{1F916}',
    description: 'AI-powered customer support that answers queries about products, orders, and shipping directly inside bot chats.',
    plan: 'Pro',
    tags: ['AI', 'LLM', 'Chatbot'],
  },
  {
    id: 3,
    name: 'Bale Payment Gateway',
    icon: '\u{1F4B3}',
    description: 'Full Bale wallet integration for WooCommerce checkout. Supports free standalone mode and Pro connected mode.',
    plan: 'Free',
    tags: ['Bale', 'Payment', 'WooCommerce'],
  },
  {
    id: 4,
    name: 'Live Catalog Sync',
    icon: '\u{1F4CB}',
    description: 'Keep your in-bot product catalog in sync with WooCommerce with rich image rendering and live stock monitoring.',
    plan: 'Pro',
    tags: ['Sync', 'Catalog', 'Real-time'],
  },
  {
    id: 5,
    name: 'Notification Engine',
    icon: '\u{1F514}',
    description: 'Instant order status alerts pushed to Telegram, Bale, Eitaa, and Rubika simultaneously.',
    plan: 'Pro',
    tags: ['Notifications', 'Push', 'Alerts'],
  },
  {
    id: 6,
    name: 'License Vault',
    icon: '\u{1F512}',
    description: 'Secure license key management with domain binding, transient caching, and one-click revocation.',
    plan: 'VIP',
    tags: ['Security', 'Licensing', 'DRM'],
  },
])
</script>