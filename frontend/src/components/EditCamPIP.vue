<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="PencilSquareIcon" class="h-8 text-white"/>
			<h1 class="mt-0 ml-2">Edit Cam PIP</h1>
		</div>
		<p class="mt-2">Here you can edit the overlay for each camera.</p>
		<KonvaEdit konva_task="pip"/>

	</div>
</template>

<script>
import { ref, reactive, computed, onMounted } from 'vue';
import HIcon from '@/components/HIcon.vue';
import strasseImg from '@/assets/strasse_720p.jpeg';
import { Switch } from '@headlessui/vue';
import KonvaEdit from '@/components/KonvaEdit.vue';


export default {
  components: { KonvaEdit },
}

</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>
