<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="BugAntIcon" class="h-8 text-white"/>
			<h1 class="mt-0 ml-2">Edit CAM Overlay</h1>
		</div>
		<p class="mt-2">Here you can edit the overlay for each camera.</p>
		<!-- Toolbar for mode selection -->
		<div class="flex space-x-2 mb-2">
			<button @click="mode = 'line'" :class="mode === 'line' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Line</button>
			<button @click="mode = 'arrow'" :class="mode === 'arrow' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Arrow</button>
		</div>
		<v-stage :config="configKonva" @mousedown="handleMouseDown" @mousemove="handleMouseMove" @mouseup="handleMouseUp">
			<v-layer>
				<v-circle :config="configCircle"></v-circle>
				<v-line v-for="(line, idx) in filteredLines" :key="'line-' + idx" :config="line.config"></v-line>
				<v-arrow v-for="(arrow, idx) in filteredArrows" :key="'arrow-' + idx" :config="arrow.config"></v-arrow>
			</v-layer>
		</v-stage>
		<hr>
	</div>
</template>

<script setup >
import { ref, reactive, computed } from 'vue';
import HIcon from '@/components/HIcon.vue'

const configKonva = reactive({
  width: 200,
  height: 200
});
const configCircle = reactive({
  x: 100,
  y: 100,
  radius: 70,
  fill: "red",
  stroke: "black",
  strokeWidth: 4
});

const lines = ref([]);
const isDrawing = ref(false);
const currentLine = ref(null);
const mode = ref('line'); // 'line' or 'arrow'

const filteredLines = computed(() => lines.value.filter(item => item.type === 'line'));
const filteredArrows = computed(() => lines.value.filter(item => item.type === 'arrow'));

function getRelativePointerPos(e) {
  const stage = e.target.getStage();
  const pointer = stage.getPointerPosition();
  return [pointer.x, pointer.y];
}

function handleMouseDown(e) {
  isDrawing.value = true;
  const pos = getRelativePointerPos(e);
  if (mode.value === 'line') {
    currentLine.value = {
      type: 'line',
      config: {
        points: [...pos, ...pos],
        stroke: 'blue',
        strokeWidth: 2,
        lineCap: 'round',
        lineJoin: 'round',
      }
    };
  } else if (mode.value === 'arrow') {
    currentLine.value = {
      type: 'arrow',
      config: {
        points: [...pos, ...pos],
        pointerLength: 10,
        pointerWidth: 10,
        fill: 'blue',
        stroke: 'blue',
        strokeWidth: 2,
        lineCap: 'round',
        lineJoin: 'round',
      }
    };
  }
  lines.value.push(currentLine.value);
}

function handleMouseMove(e) {
  if (!isDrawing.value) return;
  const pos = getRelativePointerPos(e);
  const last = currentLine.value;
  if (last) {
    last.config.points = [last.config.points[0], last.config.points[1], pos[0], pos[1]];
  }
}

function handleMouseUp(e) {
  isDrawing.value = false;
  currentLine.value = null;
}
</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>
