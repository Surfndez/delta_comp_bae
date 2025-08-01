<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="PencilSquareIcon" class="h-8 text-white"/>
			<h1 class="mt-0 ml-2">Edit Cam Overlay</h1>
		</div>
		<p class="mt-2">Here you can edit the overlay for each camera.</p>
		<!-- Toolbar for mode selection -->
		<div class="flex space-x-2 mb-2">
			<button @click="mode = 'line'" :class="mode === 'line' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Line</button>
			<button @click="mode = 'arrow'" :class="mode === 'arrow' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Arrow</button>
			<button @click="mode = 'text'" :class="mode === 'text' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Text</button>
			<button @click="mode = 'move'" :class="mode === 'move' ? 'bg-blue-500 text-white' : 'bg-gray-200'">Move</button>
			<button @click="mode = 'delete'" :class="mode === 'delete' ? 'bg-red-500 text-white' : 'bg-gray-200'">Delete</button>
		</div>
		<!-- Konva drawing area -->
		<v-stage :config="configKonva" @mousedown="handleMouseDown" @mousemove="handleMouseMove" @mouseup="handleMouseUp" @click="handleSelect">
			<v-layer>
				<v-image :config="{ x: 0, y: 0, width: configKonva.width, height: configKonva.height, image: imageObj }" />
				<v-line v-for="(line, idx) in filteredLines" :key="'line-' + idx" :config="line.config"></v-line>
				<v-arrow v-for="(arrow, idx) in filteredArrows" :key="'arrow-' + idx" :config="arrow.config"></v-arrow>
				<v-text v-for="(text, idx) in filteredTexts"
					:key="'text-' + idx"
					:config="{
						...text.config,
						draggable: mode === 'move',
						listening: true
					}"
					@dragend="(e) => handleTextDragEnd(e, text)"
				></v-text>
				<!-- Handles for selected object -->
				<v-circle v-if="selectedObject" :config="handleConfig('start')" @mousedown="(e) => handleHandleDown(e, 'start')"></v-circle>
				<v-circle v-if="selectedObject" :config="handleConfig('end')" @mousedown="(e) => handleHandleDown(e, 'end')"></v-circle>
			</v-layer>
		</v-stage>
		<!-- Text input for adding text -->
		<input
      v-if="textInputVisible"
      ref="textInputRef"
      v-model="textInput"
      :style="{ position: 'fixed', left: textInputStagePos.x + 'px', top: textInputStagePos.y + 'px', zIndex: 1000, fontSize: '20px', padding: '2px', border: '1px solid #ccc', borderRadius: '4px', background: 'white', width: '180px' }"
      @keydown.enter.prevent="confirmTextInput"
      @blur="confirmTextInput"
      placeholder="Enter text..."
    />
		<code>{{ overlays_intern }}</code>
	</div>
</template>

<script setup >
import { ref, reactive, computed, onMounted, getCurrentInstance } from 'vue';
import HIcon from '@/components/HIcon.vue'
import strasseImg from '@/assets/strasse_720p.jpeg';

const configKonva = reactive({
  width: 1280,
  height: 720
});

const isDrawing = ref(false);
const currentLine = ref(null);
const mode = ref('line'); // 'line', 'arrow', 'text', 'move', or 'delete'

const textInput = ref('');
const textInputVisible = ref(false);
const textInputPos = ref({ x: 0, y: 0 });
const textInputStagePos = ref({ x: 0, y: 0 });
const textInputRef = ref(null);

const selectedObject = ref(null); // The selected overlay object
const draggingHandle = ref(null); // 'start' or 'end' or null
const hitTolerance = ref(12); // pixels allowed to miss an object by

// Use getCurrentInstance to access proxy for this.overlays
const internalInstance = getCurrentInstance();
const overlays = computed({
  get() {
    return internalInstance?.proxy?.overlays_intern || [];
  },
  set(val) {
    if (internalInstance?.proxy) internalInstance.proxy.overlays_intern = val;
  }
});

const filteredLines = computed(() => overlays.value.filter(item => item.type === 'line'));
const filteredArrows = computed(() => overlays.value.filter(item => item.type === 'arrow'));
const filteredTexts = computed(() => overlays.value.filter(item => item.type === 'text'));

function snap_coordinates(x, y) {
  let grid = 10; // Snap to grid every 25 pixels
  let snapX = Math.round(x / grid) * grid;
  let snapY = Math.round(y / grid) * grid;
  // console.log(`Snapping coordinates: (${x}, ${y}) to (${snapX}, ${snapY})`);
  return [snapX, snapY];
}

function getRelativePointerPos(e) {
  const stage = e.target.getStage();
  const pointer = stage.getPointerPosition();
  return [pointer.x, pointer.y];
}

function handleMouseDown(e) {
  if (mode.value === 'move') return; // Don't draw in move mode
  if (mode.value === 'delete') {
    let [mx, my] = getRelativePointerPos(e);
	[mx, my] = snap_coordinates(mx, my);
    let minDist = Infinity;
    let closestIdx = -1;
    overlays.value.forEach((item, idx) => {
      if (item.type === 'text') {
        const textCfg = item.config;
        const fontSize = textCfg.fontSize || 20;
        // Estimate width using canvas context for better accuracy
        let width = 0;
        try {
          const stage = e.target.getStage();
          const layer = stage.findOne('Layer');
          if (layer && stage) {
            const context = layer.getContext()._context;
            context.save();
            context.font = `${fontSize}px Arial`;
            width = context.measureText(textCfg.text || '').width;
            context.restore();
          }
        } catch {
          width = (textCfg.text?.length || 1) * fontSize * 0.6;
        }
        const height = fontSize;
        // Fix: y is the baseline, so bounding box is y to y + height
        if (
          mx >= textCfg.x &&
          mx <= textCfg.x + width &&
          my >= textCfg.y &&
          my <= textCfg.y + height
        ) {
          minDist = 0;
          closestIdx = idx;
        }
      } else {
        const pts = item.config.points;
        if (pts && pts.length >= 4) {
          const dist = distanceToSegment(mx, my, pts[0], pts[1], pts[2], pts[3]);
          if (dist < minDist && dist <= hitTolerance.value) {
            minDist = dist;
            closestIdx = idx;
          }
        }
      }
    });
    if (closestIdx !== -1) {
      overlays.value.splice(closestIdx, 1);
    }
    return;
  }
  if (mode.value === 'text') {
    const pos = getRelativePointerPos(e);
    textInputPos.value = { x: pos[0], y: pos[1] };
    // Convert stage coordinates to page coordinates for input placement
    const stage = e.target.getStage();
    const containerRect = stage.container().getBoundingClientRect();
    textInputStagePos.value = {
      x: containerRect.left + pos[0],
      y: containerRect.top + pos[1]
    };
    textInput.value = '';
    textInputVisible.value = true;
    setTimeout(() => {
      if (textInputRef.value) textInputRef.value.focus();
    }, 0);
    return;
  }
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
  if (currentLine.value) overlays.value.push(currentLine.value);
}

function handleMouseMove(e) {
  // If dragging a handle in move mode, update the points directly
  if (mode.value === 'move' && selectedObject.value && draggingHandle.value) {
    const pos = getRelativePointerPos(e);
    const points = selectedObject.value.config.points;
	let [snapX, snapY] = snap_coordinates(pos[0], pos[1]);
    if (draggingHandle.value === 'start') {  // start of the line / arrow
      points[0] = snapX;
      points[1] = snapY;
    } else if (draggingHandle.value === 'end') {  // end of the line / arrow
      points[2] = snapX;
      points[3] = snapY;
    }
    return;
  }
  // If not drawing, do nothing
  if (!isDrawing.value) return;
  // If drawing, update the current line's end point
  const pos = getRelativePointerPos(e);
  const last = currentLine.value;
  if (last) {
    last.config.points = [last.config.points[0], last.config.points[1], pos[0], pos[1]];
  }
}

function handleMouseUp(e) {
  // If dragging a handle in move mode, just stop dragging
  if (mode.value === 'move') {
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
  // If not in move mode, do nothing
  if (mode.value !== 'move') return;
  // If called from click event, find closest object
  if (objOrEvent && objOrEvent.evt) {
    const [mx, my] = getRelativePointerPos(objOrEvent);
    let minDist = Infinity;
    let closest = null;
    for (const item of overlays.value) {
      if (item.type === 'text') continue;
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
  // If not in move mode, do nothing
  if (mode.value !== 'move') return;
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

function confirmTextInput() {
  if (textInput.value.trim() !== '') {
    overlays.value.push({
      type: 'text',
      config: {
        x: textInputPos.value.x,
        y: textInputPos.value.y,
        text: textInput.value,
        fontSize: 20,
        fill: 'black',
        draggable: false,
      }
    });
  }
  textInputVisible.value = false;
  textInput.value = '';
}

function handleTextDragEnd(e, textObj) {
  const pos = e.target.position();
  textObj.config.x = pos.x;
  textObj.config.y = pos.y;
}

const imageObj = ref(null);
onMounted(() => {
  const img = new window.Image();
  img.src = strasseImg;
  img.onload = () => {
    imageObj.value = img;
  };
});
</script>

<script>
  export default {
    data() {
      return {
        overlays_intern: [],
      };
    }
  };
</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>
