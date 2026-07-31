<template>
  <div class="max-w-6xl mx-auto px-4 py-16">
    <h1 class="text-4xl font-bold text-center mb-4">Pricing</h1>
    <p class="text-center text-gray-600 dark:text-gray-300 mb-12">Choose the plan that fits your business</p>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto">
      <div v-for="plan in plans" :key="plan.id"
        class="border rounded-xl p-6 flex flex-col"
        :class="plan.featured ? 'border-blue-500 ring-2 ring-blue-500' : 'border-gray-200 dark:border-gray-700'">
        <div class="text-center mb-4">
          <h3 class="text-xl font-bold">{{ plan.name }}</h3>
          <p class="text-sm text-gray-500">{{ plan.subtitle }}</p>
        </div>
        <div class="text-center py-4">
          <span class="text-4xl font-extrabold">{{ plan.price }}</span>
          <span class="text-gray-500">{{ plan.period }}</span>
        </div>
        <ul class="space-y-3 flex-1 mb-6">
          <li v-for="f in plan.features" :key="f" class="flex items-start gap-2">
            <span class="text-green-500 shrink-0">&#10003;</span>
            <span class="text-sm">{{ f }}</span>
          </li>
          <li v-for="f in plan.limits" :key="f" class="flex items-start gap-2 text-gray-400">
            <span class="text-red-400 shrink-0">&#10007;</span>
            <span class="text-sm">{{ f }}</span>
          </li>
        </ul>
        <NuxtLink :to="plan.ctaLink"
          class="block text-center py-2 rounded-lg font-semibold transition"
          :class="plan.featured ? 'bg-blue-600 text-white hover:bg-blue-700' : 'border border-gray-300 hover:bg-gray-50'">
          {{ plan.cta }}
        </NuxtLink>
      </div>
    </div>
  </div>
</template>

<script setup>
const plans = [
  { id: 'free', name: 'Free', subtitle: 'Standalone', price: '$0', period: '/mo', featured: false, cta: 'Get Started', ctaLink: '/activate', features: ['Bale Payment Gateway', 'Email Notifications', 'Basic Features'], limits: ['No AI Support', 'No Multi-Platform Push'] },
  { id: 'pro', name: 'Pro', subtitle: 'Connected', price: '$29', period: '/mo', featured: false, cta: 'Go Pro', ctaLink: '/activate', features: ['Bale Gateway', 'AI Chat Support', 'Multi-Platform Push', 'Catalog Search'], limits: ['Max 3 domains'] },
  { id: 'vip', name: 'VIP', subtitle: 'Full', price: '$79', period: '/mo', featured: true, cta: 'Go VIP', ctaLink: '/activate', features: ['All Pro Features', 'Dynamic Gateway Routing', 'Unlimited Platforms', 'Priority Support', 'Custom Branding'], limits: [] },
]
</script>
