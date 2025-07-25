<template>
	<div style="position: absolute; top:0; left:0; width:100%; height:100%;" class="bg-gray-900 flex items-center justify-center">
		<div class="container w-fit">
			<div class="flex justify-center">
				<HIcon name="LockClosedIcon" class="h-8 text-white"/>
				<h1 class="mt-0 ml-2" style="line-height: unset">Login EdgeControl</h1>
			</div>
			<div class="flex justify-center">
				<p><span class="text-gray-200">Host:</span> edgekit-113</p>
			</div>
			<div class="w-fit">
				<p class="w-min mt-4">Username</p><!--input v-model="username"/-->
				<input class="mt-2 border-[1px] border-btn_dark" v-model="username" />
				<p class="mt-3 w-min">Password</p><input v-model="password" type="password" v-on:keyup.enter="login"/><br>
				<div class="flex mt-4">
					<button @click="login" :disabled="logging_in">Login</button>
					<p class="ml-4 self-center text-red-500"  :class="[failed == false? 'hidden' : '']">Login failed!</p>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
	import HIcon from '@/components/HIcon.vue'
</script>

<script>

	import { mapActions, mapStores, mapState } from 'pinia'
	import { usePublicStore } from '@/stores/public'


	export default {
		computed: {
			...mapStores(usePublicStore),
			...mapState(usePublicStore, {
				states(store) {
					return store.states
				},
				pid(store) {
					return store.pid
				},
			}),
		},
		data() {
			return {
				channel: null,
				username: "",
				password: "",
				logging_in: false,
				failed: false,
			}
		},
		methods: {
			...mapActions(usePublicStore, ["set_active_component"]),
			login() {
				console.log("Starting login")
				let data = {username: this.username, password: this.password}
				this.logging_in = true;
				// console.log(data)
				window.public_channel.push("direct_message", {from: this.pid, to: "client_management@edgekit", value: "login", data: data})
			},
			init_component() {
				this.set_active_component(this)
			},
		},
		mounted() {
			this.init_component()
		},
	};

</script>

<style scoped>
	h1 {
		@apply text-white;
	}

	.container {
		@apply bg-gray-800 rounded-[15px];
		@apply p-6;
	}
</style>
