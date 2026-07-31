import { defineStore } from 'pinia'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    token: null,
    isAuthenticated: false,
  }),

  actions: {
    setToken(token) {
      this.token = token
      this.isAuthenticated = true
      if (process.client) {
        localStorage.setItem('auth_token', token)
      }
    },
    logout() {
      this.user = null
      this.token = null
      this.isAuthenticated = false
      if (process.client) {
        localStorage.removeItem('auth_token')
      }
    },
  },
})
