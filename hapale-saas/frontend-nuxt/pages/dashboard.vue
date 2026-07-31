<template>
  <div class="max-w-6xl mx-auto px-4 py-16">
    <h1 class="text-3xl font-bold mb-8">Dashboard</h1>
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <div v-for="s in stats" :key="s.label" class="border rounded-xl p-6 text-center">
        <p class="text-3xl font-bold">{{ s.value }}</p>
        <p class="text-sm text-gray-500 mt-1">{{ s.label }}</p>
      </div>
    </div>
    <div class="border rounded-xl p-6">
      <h2 class="text-lg font-semibold mb-4">Recent Activity</h2>
      <ul class="space-y-3">
        <li v-for="a in activities" :key="a.id" class="flex items-center gap-3 text-sm">
          <span>{{ a.icon }}</span>
          <span class="flex-1">{{ a.desc }}</span>
          <span class="text-xs text-gray-400">{{ a.time }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
const stats = [{ value: '3', label: 'Active Licenses' }, { value: '12', label: 'Connected Domains' }, { value: '847', label: 'Orders Synced' }]
const activities = [
  { id: 1, icon: '\u2705', desc: 'License renewed #A1B2C3', time: '2h ago' },
  { id: 2, icon: '\u{1F6D2}', desc: 'Order #4521 synced', time: '5h ago' },
  { id: 3, icon: '\u{1F4AC}', desc: 'AI: 12 new conversations', time: '1d ago' },
]
</script>
