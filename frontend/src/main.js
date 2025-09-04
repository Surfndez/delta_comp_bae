import { createApp, defineAsyncComponent } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from '@/App.vue'
import VueKonva from 'vue-konva';
import('@/index.css')
import('@/fonts.css')


// import vue components and configure router
import EditCamOverlay from "@/components/EditCamOverlay.vue"
import EditCamPBP from "@/components/EditCamPBP.vue"
import EditCamPIP from "@/components/EditCamPIP.vue"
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
			path: '/config/cam_pip',
			component: EditCamPIP,
			name: "EditCamPIP",
		},
		{
			path: '/config/cam_pbp',
			component: EditCamPBP,
			name: "EditCamPBP",
		},
		{
			path: '/:pathMatch(.*)*',
			component: PageNotFound,
			name: "PageNotFound",
		}
	],
})



/*
import { wsconnect } from "@nats-io/nats-core";

const conn = wsconnect({
	servers: ["ws://"+location.hostname+":8080/"],
}).then((nc) => {
	console.log("Connected to NATS server")
	nc.subscribe("public", {
		callback: (err, msg) => {
			if (err) {
				console.error("Error receiving message:", err)
				return
			}
			console.log("Received message:", msg)
			console.log("Message data:", msg.data)
			const data = msg.string()
			console.log("Decoded data:", data)
			// const data = JSON.parse(msg.data)
			// console.log("Received data:", data)
			// if (data.pid) {
			// 	this.pid = data.pid
			// }
		},
	})

	nc.subscribe("cam_streaming.stream_frame.cam_0", {
		callback: (err, msg) => {
			if (err) {
				console.error("Error receiving message:", err)
				return
			}
			//console.log("Received cam message:", msg)
			let data = msg.string()
			data = JSON.parse(data)
			//console.log("Decoded cam data:", data)
			let frame = "data:image/jpeg;base64," + data["frame"]
			window.imageObj.src = frame
			//console.log(window.imageObj)
		},
	})
	console.log("Subscribed to cam_streaming.stream_frame.cam_0")
	nc.publish("public", "Hello from NATS client!")
	nc.request("auth.login", JSON.stringify({
		username: "admin",
		password: true,
	}), { timeout: 1000 }).then((response) => {
		response = response.string()
		console.log("Login response:", response)
	}).catch((err) => {
		console.error("Login error:", err)
	})
	console.log(nc.status())

}
).catch((err) => {
	console.error("Error connecting to NATS server:", err)
})
console.log("Socket initialized")
*/


// MARK: assemble vue app
const app = createApp(App)
app.config.devtools = true
app.use(pinia)
app.use(router)
app.use(VueKonva);
app.mount('#app')

window.router = router
