import { createApp, defineAsyncComponent } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from '@/App.vue'
import('@/index.css')
import('@/fonts.css')

import Design from "@/components/Design.vue"
import PageNotFound from "@/components/PageNotFound.vue"


const pinia = createPinia()
// MARK: router
const router = createRouter({
	history: createWebHistory(),
	routes: [
		{
			path: '/design',
			component: Design,
			name: "Design",
		},
		{
			path: '/:pathMatch(.*)*',
			component: PageNotFound,
			name: "PageNotFound",
		}
	],
})

// MARK: assemble vue app
const app = createApp(App)
app.config.devtools = true
app.use(pinia)
app.use(router)
app.mount('#app')

window.router = router

import { usePublicStore } from '@/stores/public'
const presences = usePublicStore()
presences.init_socket()
