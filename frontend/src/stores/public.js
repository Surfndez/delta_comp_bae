import { defineStore } from 'pinia'

export const usePublicStore = defineStore('public', {
	state: () => ({
		pid: "",
	}),
	getters: {
		states_all(state) {
			return state.states;
		},
	},
	actions: {
		deinit_socket() {
			console.log("De-Init socket now...")
		},
		init_socket() {
			console.log("Init socket now...")
			if (window.location.pathname != "/design") {
				localStorage.removeItem("token");
				document.cookie = 'token=; Max-Age=0';
			}
			window.onbeforeunload = this.deinit_socket
			console.log("Opening socket...")
			var username = "fastapi_user" + (Math.random() * 100000).toFixed(0)


		},
		set_active_component(new_component) {
			this.active_component = new_component
		},
	},
})