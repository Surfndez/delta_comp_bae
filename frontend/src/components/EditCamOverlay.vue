<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="BugAntIcon" class="h-8 text-white"/>
			<h1 class="mt-0 ml-2">Edit CAM Overlay</h1>
		</div>
		<p class="mt-2">Here you can edit the overlay for each camera.</p>
		<v-stage :config="configKonva">
			<v-layer>
				<v-circle :config="configCircle"></v-circle>
			</v-layer>
		</v-stage>
		<hr>
		<vp-editor v-model:history="history" v-model:settings="settings" @save="downloadSvg" :tools @draw="logEvent"></vp-editor>
	</div>
</template>

<script setup lang="ts">
	import HIcon from '@/components/HIcon.vue'
	import { ref } from 'vue';
	import { VpEditor, useAllTools, downloadSvg, type ImageHistory, createSettings, type DrawEvent } from 'vue-paint'

// Add the tools you like to use, or call useAllTools to make use of all available tools
const { tools } = useAllTools()

// The history can be manipulated programmatically, and used to persist the image
const history = ref<ImageHistory<typeof tools>>([])

// Settings are mainly changed through the toolbar, but you have full control over the settings, if you want to change active tool, color, thickness etc.
// Use the utility function createSettings to set it up, where you pass the tools you're using along with any start settings.
const settings = createSettings(tools, { color: "#c82d2d" , angleSnap: false})

</script>
<script lang="ts">
	export default {
		data() {
			return {
			configKonva: {
				width: 200,
				height: 200
			},
			configCircle: {
				x: 100,
				y: 100,
				radius: 70,
				fill: "red",
				stroke: "black",
				strokeWidth: 4
			}
			};
		}
	};

	function logEvent(event: DrawEvent) {
		console.log(event.posEnd.x, event.posEnd.y);
		event.posEnd.x = event.posEnd.x - event.posEnd.x%50;
		event.posEnd.y = event.posEnd.y - event.posEnd.y%50;
		console.log(event.posEnd.x, event.posEnd.y);
		return event;
	};
</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>

<style>
	.vp-editor svg.vp-image {
		background: gray;
	}
</style>