import { defineStore } from 'pinia'

export const useLicenseStore = defineStore('license', {
  state: () => ({
    key: null,
    plan: 'FREE',
    expiresAt: null,
    domains: [],
  }),

  actions: {
    setLicense(data) {
      this.key = data.key
      this.plan = data.plan
      this.expiresAt = data.expires_at
      this.domains = data.domains || []
    },
  },
})
