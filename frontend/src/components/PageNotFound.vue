<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="BugAntIcon" class="h-8 text-white"/>
			<h1 class="mt-0 ml-2">Page not found!</h1>
		</div>
		<p class="mt-2">The page you are looking for does not exist!</p>
	</div>
</template>

<script setup>
	import HIcon from '@/components/HIcon.vue'
</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>