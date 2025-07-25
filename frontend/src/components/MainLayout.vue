<template>
	<h1 class="mt-0">Device Details</h1>
	<h2>General</h2>
	<div class="key-value-grid">
		<label>Edgekit ID:</label>
		<p>{{ device.e_id }}</p>

		<label>Config ID:</label>
		<p>T-CM1FP1T1SK3U2E2-I15-MGLD2/ssd:1</p>

		<label>Edgekit name:</label>
		<p>Edgekit 00000004</p>

		<label>VPN Status:</label>
		<p>Offline</p>

		<label>SSH Access:</label>
		<p class="flex" style="display: inline-flex;align-items: center;">
			<HIcon name="LockClosedIcon" class="h-6"/>Locked - VPN offline
			<button class="ml-2 flex">
				<HIcon name="LockOpenIcon" class="h-6 mr-1"/>
				Unlock for</button>

			  <Popover class="relative" v-slot="{ open }">
				<PopoverButton class="button ml-2 flex">Solutions
					<HIcon name="ChevronDownIcon" class="h-6 ml-1" :class="{ 'rotate-180 transform': open }"/>
				</PopoverButton>
			
				<PopoverPanel class="absolute z-10 w-60">
					<div class="overflow-hidden rounded-lg shadow-lg ring-1 ring-black/5 m-2 p-2 bg-accent-400 text-gray-900">
						<div class="grid grid-cols-2">
							<a href="/analytics">Analytics</a>
							<a href="/engagement">Engagement</a>
							<a href="/security">Security</a>
							<a href="/integrations">Integrations</a>
						</div>
					</div>
			
				</PopoverPanel>
			  </Popover>
		</p>

		<label>Nvidia Board:</label>
		<p>{{ monitoring.board }}</p>

		<label>Ubuntu Version:</label>
		<p>{{ monitoring.ubuntu_version }}</p>

		<label>L4T Version:</label>
		<p>{{ monitoring.l4t_release }}</p>

		<label>Description:</label>
		<pre>Edgekit 00000005 - Currently in use for Nemo as LTE Router!</pre>
	</div>

	<h2>System Status</h2>
	<div class="key-value-grid">
		<label>Status update:</label>
		<p>Tue, 24 Oct 2023 17:51:23 GMT</p>

		<label>Power Mode:</label>
		<p>{{ monitoring.power_mode }}</p>

		<label>System temperature:</label>
		<p>{{ monitoring.temperature }} °C</p>

		<label>Memory used:</label>
		<p>{{ monitoring.mem_used }}</p>

		<label>Button Test</label>
		<button>Press me!</button>

		<label>Power Mode:</label>
		<p>{{ monitoring.power_mode }}</p>
	</div>
</template>

<script setup>
	import { Popover, PopoverButton, PopoverPanel } from '@headlessui/vue'
	import HIcon from '@/components/HIcon.vue'

</script>

<script>

	import { mapStores, mapState } from 'pinia'
	import { usePresencesStore } from '@/stores/presences'
	import { useDeviceStore } from '@/stores/device'

	export default {
		computed: {
			...mapStores(usePresencesStore),
			...mapStores(useDeviceStore),
			...mapState(usePresencesStore, {
				presences(store) {  // get the information from the presencesStore
					return store;
				}
			}),
			...mapState(useDeviceStore, {
				device(store) {  // get the device information from the deviceStore
					return store;
				}
			}),
			monitoring() {  // get the monitoring information from the presences store with shorter variable names
				return this.presences.monitoring;
			},
		},
		data() {
			return {
			};
		}
	};

</script>

<style scoped>
	h1 {
		@apply text-white;
	}

	.key-value-grid {
		@apply grid gap-x-4 gap-y-2 grid-flow-row content-center;
		grid-template-columns: minmax(200px, auto) minmax(100px, 1fr);
	}

	label {
		display: inline-flex;
		align-items: center;
	}
</style>