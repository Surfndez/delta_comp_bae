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
			<button @click="mode = 'select'" :class="mode === 'select' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Select</button>
		</div>
		<v-stage :config="configKonva" @mousedown="handleMouseDown" @mousemove="handleMouseMove" @mouseup="handleMouseUp" @click="handleSelect">
			<v-layer>
				<v-circle :config="configCircle"></v-circle>
				<v-line v-for="(line, idx) in filteredLines" :key="'line-' + idx" :config="line.config"></v-line>
				<v-arrow v-for="(arrow, idx) in filteredArrows" :key="'arrow-' + idx" :config="arrow.config"></v-arrow>
				<!-- Handles for selected object -->
				<v-circle v-if="selectedObject" :config="handleConfig('start')" @mousedown="(e) => handleHandleDown(e, 'start')"></v-circle>
				<v-circle v-if="selectedObject" :config="handleConfig('end')" @mousedown="(e) => handleHandleDown(e, 'end')"></v-circle>
			</v-layer>
		</v-stage>
		<hr>
	</div>
</template>

<script setup >
import { ref, reactive, computed } from 'vue';
import HIcon from '@/components/HIcon.vue'

const configKonva = reactive({
  width: 400,
  height: 400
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
const mode = ref('line'); // 'line', 'arrow', or 'select'

const selectedObject = ref(null); // The selected line/arrow
const draggingHandle = ref(null); // 'start' or 'end' or null
const hitTolerance = ref(12); // pixels allowed to miss an object by

const filteredLines = computed(() => lines.value.filter(item => item.type === 'line'));
const filteredArrows = computed(() => lines.value.filter(item => item.type === 'arrow'));

function getRelativePointerPos(e) {
  const stage = e.target.getStage();
  const pointer = stage.getPointerPosition();
  return [pointer.x, pointer.y];
}

function handleMouseDown(e) {
  if (mode.value === 'select') return; // Don't draw in select mode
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
  if (currentLine.value) lines.value.push(currentLine.value);
}

function handleMouseMove(e) {
  if (mode.value === 'select' && selectedObject.value && draggingHandle.value) {
    const pos = getRelativePointerPos(e);
    const points = selectedObject.value.config.points;
    if (draggingHandle.value === 'start') {
      points[0] = pos[0];
      points[1] = pos[1];
    } else if (draggingHandle.value === 'end') {
      points[2] = pos[0];
      points[3] = pos[1];
    }
    return;
  }
  if (!isDrawing.value) return;
  const pos = getRelativePointerPos(e);
  const last = currentLine.value;
  if (last) {
    last.config.points = [last.config.points[0], last.config.points[1], pos[0], pos[1]];
  }
}

function handleMouseUp(e) {
  if (mode.value === 'select') {
    draggingHandle.value = null;
    return;
  }
  isDrawing.value = false;
  currentLine.value = null;
}

function distanceToSegment(px, py, x1, y1, x2, y2) {
  // Calculate the distance from point (px,py) to the segment (x1,y1)-(x2,y2)
  const dx = x2 - x1;
  const dy = y2 - y1;
  if (dx === 0 && dy === 0) {
    return Math.hypot(px - x1, py - y1);
  }
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)));
  const projX = x1 + t * dx;
  const projY = y1 + t * dy;
  return Math.hypot(px - projX, py - projY);
}

function handleSelect(objOrEvent) {
  if (mode.value !== 'select') return;
  // If called from click event, find closest object
  if (objOrEvent && objOrEvent.evt) {
    const [mx, my] = getRelativePointerPos(objOrEvent);
    let minDist = Infinity;
    let closest = null;
    for (const item of lines.value) {
      const pts = item.config.points;
      if (pts.length < 4) continue;
      const dist = distanceToSegment(mx, my, pts[0], pts[1], pts[2], pts[3]);
      if (dist < minDist && dist <= hitTolerance.value) {
        minDist = dist;
        closest = item;
      }
    }
    selectedObject.value = closest;
  } else {
    // Called directly with object (legacy, e.g. from @click)
    selectedObject.value = objOrEvent;
  }
}

function handleHandleDown(e, which) {
  if (mode.value !== 'select') return;
  draggingHandle.value = which;
  e.cancelBubble = true; // Prevent stage mousedown
}

function handleConfig(which) {
  if (!selectedObject.value) return {};
  const points = selectedObject.value.config.points;
  const [x, y] = which === 'start' ? [points[0], points[1]] : [points[2], points[3]];
  return {
    x,
    y,
    radius: 6,
    fill: 'red',
    stroke: 'white',
    strokeWidth: 2,
    draggable: false,
    listening: true,
    visible: true,
  };
}
</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>
