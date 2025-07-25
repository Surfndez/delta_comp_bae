import { createApp, defineAsyncComponent } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from '@/App.vue'
import VueKonva from 'vue-konva';
import('@/index.css')
import('@/fonts.css')


// import vue components and configure router
import EditCamOverlay from "@/components/EditCamOverlay.vue"
import PageNotFound from "@/components/PageNotFound.vue"

const pinia = createPinia()
// MARK: router
const router = createRouter({
	history: createWebHistory(),
	routes: [
		{
			path: '/',
			component: EditCamOverlay,
			name: "EditCamOverlay",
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
app.use(VueKonva);
app.mount('#app')

window.router = router
