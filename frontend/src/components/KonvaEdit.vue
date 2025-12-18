<template>
  <div>
    <!-- Toolbar for mode selection -->
    <div v-if="konva_task == 'overlay'" class="flex space-x-2 mb-2 items-center">
      <button @click="mode = 'line'"
        :class="mode === 'line' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-black'">Line</button>
      <button @click="mode = 'arrow'"
        :class="mode === 'arrow' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-black'">Arrow</button>
      <button @click="mode = 'text'"
        :class="mode === 'text' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-black'">Text</button>
      <button @click="mode = 'move'"
        :class="mode === 'move' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-black'">Move</button>
      <button @click="mode = 'delete'"
        :class="mode === 'delete' ? 'bg-red-500 text-white' : 'bg-gray-200 text-black'">Delete</button>

      <!-- Headless UI Switch for grid snap -->
      <Switch v-model="snapToGrid" class="ml-2 rouded-full bg-transparent border-transparent">
        <span class="sr-only">Snap to grid</span>
        <span :class="snapToGrid ? 'bg-blue-600' : 'bg-gray-300'"
          class="relative inline-flex h-6 w-11 items-center rounded-full transition-colors">
          <span :class="snapToGrid ? 'translate-x-6' : 'translate-x-1'"
            class="inline-block h-4 w-4 transform rounded-full bg-white transition-transform"></span>
        </span>
        <span class="ml-2 text-l text-gray-50 select-none">Snap to grid</span>
      </Switch>
      <!-- Stroke/color controls for selected line/arrow -->
      <div
        v-if="mode === 'move' && selectedObject && (selectedObject.type === 'line' || selectedObject.type === 'arrow')"
        class="flex items-center space-x-2 ml-4">
        <label class="text-l text-gray-50">Stroke width:</label>
        <input type="number" min="1" max="20" v-model.number="selectedObject.strokeWidth"
          class="w-16 px-1 py-0.5 border rounded" />
        <label class="text-l text-gray-50">Color:</label>
        <input type="color" :value="selectedObject.stroke" @input="onArrowLineColorChange($event.target.value)"
          class="w-8 h-8 p-0 border rounded" />
      </div>
      <!-- Font size/color controls for selected text -->
      <div v-if="mode === 'move' && selectedObject && selectedObject.type === 'text'"
        class="flex items-center space-x-2 ml-4">
        <label class="text-l text-gray-50">Font size:</label>
        <input type="number" min="8" max="100" v-model.number="selectedObject.fontSize"
          class="w-16 px-1 py-0.5 border rounded" />
        <label class="text-l text-gray-50">Color:</label>
        <input type="color" v-model="selectedObject.fill" class="w-8 h-8 p-0 border rounded" />
      </div>
      <!-- Save overlay -->
      <!--button @click="save_overlay" class="ml-auto bg-green-500 text-white px-4 py-2 rounded">Save
        Overlay</button-->
    </div>
    <!-- Konva drawing area -->
    <v-stage :config="configKonva" @mousedown="handleMouseDown" @mousemove="handleMouseMove" @mouseup="handleMouseUp"
      @click="handleSelect" @mouseover="handleMouseOver" ref="stageRef">
      <v-layer>
        <!-- Background image -->
        <!--v-image v-if="konva_task == 'overlay' || konva_task == 'pip'"
          :config="{ x: 0, y: 0, width: configKonva.width, height: configKonva.height, image: imageObj }" /-->

        <!-- Elements for pip mode -->
        <!--v-image v-if="konva_task == 'pip'"
          :config="{ x: pip_position.x, y: pip_position.y, width: pip_position.width, height: pip_position.height, image: imageObj }" /-->
        <!-- Pip mode handles: top-left (tl) and bottom-right (br) -->
        <v-circle v-if="konva_task == 'pip'" :config="pipHandleConfig('tl')"
          @mousedown="(e) => handlePipHandleDown(e, 'tl')"></v-circle>
        <v-circle v-if="konva_task == 'pip'" :config="pipHandleConfig('br')"
          @mousedown="(e) => handlePipHandleDown(e, 'br')"></v-circle>

        <!-- Elements for pbp mode -->
        <!--v-image v-if="konva_task == 'pbp'"
          :crop="{ x: 0, y: 0, width: configKonva.width, height: configKonva.height }"
          :config="{ x: 0, y: 0, width: configKonva.width, height: configKonva.height, image: imageObj, cursor: 'grab' }" />
        <v-image v-if="konva_task == 'pbp'"
          :crop="{ x: 0, y: pbp_positions.y_bottom, width: configKonva.width, height: configKonva.height - pbp_positions.height_top }"
          :config="{ x: 0, y: pbp_positions.height_top, width: configKonva.width, height: configKonva.height - pbp_positions.height_top, cursor: 'grab' }" /-->
        <!-- Draggable split arrow for pbp mode (vertical only) -->
        <!-- arrow positioned at (0, height_top) with local points at y=0 to avoid double movement -->
        <v-arrow v-if="konva_task == 'pbp'" :config="{
					x: 0,
					y: pbp_positions.height_top,
					points: [0, 0, 10, 0],
					stroke: 'red',
					fill: 'red',
					strokeWidth: 10,
					draggable: true,
          cursor: 'pointer',
					dragBoundFunc: makePbpDragBound(0)
				}" @dragmove="handlePbpDragMove" @dragend="handlePbpDragEnd"></v-arrow>

        <!-- Drawn objects -->
        <v-line v-for="(line, idx) in filteredLines" :key="'line-' + idx" :config="line"></v-line>
        <v-arrow v-for="(arrow, idx) in filteredArrows" :key="'arrow-' + idx" :config="arrow"></v-arrow>
        <v-text v-for="(text, idx) in filteredTexts" :key="'text-' + idx" :config="{ ...text, draggable: mode === 'move', listening: true }" @dragmove="(e) => handleTextDragMove(e, text)" @dragend="(e) => handleTextDragEnd(e, text)"></v-text>
        <!-- Handles for selected object -->
        <v-circle v-if="selectedObject && (selectedObject.type === 'line' || selectedObject.type === 'arrow')"
          :config="handleConfig('start')" @mousedown="(e) => handleHandleDown(e, 'start')"></v-circle>
        <v-circle v-if="selectedObject && (selectedObject.type === 'line' || selectedObject.type === 'arrow')"
          :config="handleConfig('end')" @mousedown="(e) => handleHandleDown(e, 'end')"></v-circle>
        <v-circle v-if="selectedObject && (selectedObject.type === 'line' || selectedObject.type === 'arrow')"
          :config="handleConfig('middle')" @mousedown="(e) => handleHandleDown(e, 'middle')"></v-circle>
      </v-layer>
    </v-stage>
    <!-- Text input for adding text -->
    <input v-if="textInputVisible" ref="textInputRef" v-model="textInput"
      :style="{ position: 'fixed', left: textInputStagePos.x + 'px', top: textInputStagePos.y + 'px', zIndex: 1000, fontSize: '20px', padding: '2px', border: '1px solid #ccc', borderRadius: '4px', background: 'white', width: '180px', color: 'black' }"
      @keydown.enter.prevent="confirmTextInput" @blur="confirmTextInput" placeholder="Enter text..." />
    <!--
    <code v-if="konva_task == 'overlay'">{{ overlays_intern }}</code>
    <code v-if="konva_task == 'pip'">{{ pip_position }}</code>
    <code v-if="konva_task == 'pbp'">{{ pbp_positions }}</code>
    -->
  </div>
</template>

<script>
  import { ref, reactive, computed, onMounted } from 'vue';
  import HIcon from '@/components/HIcon.vue';
  import strasseImg from '@/assets/strasse_720p.jpeg';
  import { Switch } from '@headlessui/vue';

  import getCONN from '@/nats_connection.js';

  export default {
    components: { HIcon, Switch },
    props: {
      konva_task: {
        type: String,
        default: 'overlay' // or 'pip'
      }
    },
    data() {
      return {
        overlays_intern: [],
        configKonva: {
          width: 1280,
          height: 720
        },
        grid_size: 10,
        snapToGrid: true,
        isDrawing: false,
        currentLine: null,
        mode: 'line',
        textInput: '',
        textInputVisible: false,
        textInputPos: { x: 0, y: 0 },
        textInputStagePos: { x: 0, y: 0 },
        selectedObject: null,
        draggingHandle: null,
        hitTolerance: 12,
        imageObj: null,
        pbp_positions: {
          y_top: 20,
          height_top: 360,
          y_bottom: 150,
        },
        pip_position: {
          x: 10,
          y: 10,
          width: 160,
          height: 90
        },
        // pip dragging state
        pipDragging: null, // 'tl' | 'br' | null
        _pipDragStart: null,
        // pbp dragging state
        pbpDragging: null, // 'top' | 'bottom' | null
        _pbpDragStart: null,
        cam: null,
        last_update_overlays_intern: 0,
      };
    },
    computed: {
      overlays: {
        get() { return this.overlays_intern; },
        set(val) { this.overlays_intern = val; }
      },
      filteredLines() {
        return this.overlays.filter(item => item.type === 'line');
      },
      filteredArrows() {
        return this.overlays.filter(item => item.type === 'arrow');
      },
      filteredTexts() {
        return this.overlays.filter(item => item.type === 'text');
      }
    },
    methods: {
      handleMouseOver(e) {
        //console.log(e.target.attrs, e)
        let cursor = e.target.attrs.cursor
        if (cursor == undefined || (this.mode != "move" && 
            (e.target.attrs.type == "arrow" || e.target.attrs.type == "line" || e.target.attrs.type == "text")
        )) {
          cursor = 'default'
        }
        e.target.getStage().container().style.cursor = cursor;
      },
      snap_coordinates(x, y) {
        let snapX = Math.round(x / this.grid_size) * this.grid_size;
        let snapY = Math.round(y / this.grid_size) * this.grid_size;
        return [snapX, snapY];
      },
      // factory for dragBoundFunc to lock horizontal movement and clamp vertical within stage
      makePbpDragBound(fixedX) {
        return (pos) => {
          const y = Math.max(0, Math.min(this.configKonva.height, pos.y));
          return { x: fixedX, y };
        };
      },
      handlePbpDragMove(e) {
        const node = e.target;
        let y = node.y();
        if (this.snapToGrid) {
          const [, sy] = this.snap_coordinates(0, y);
          y = sy;
          node.y(y);
        }
        this.pbp_positions.height_top = Math.max(0, Math.min(this.configKonva.height, Math.round(y)));
      },
      handlePbpDragEnd(e) {
        // ensure final snap and value
        this.handlePbpDragMove(e);
      },
      getRelativePointerPos(e) {
        const stage = e.target.getStage();
        const pointer = stage.getPointerPosition();
        return [pointer.x, pointer.y];
      },
      // returns config for pip handles
      pipHandleConfig(which) {
        if (!this.pip_position) return {};
        if (which === 'tl') {
          return {
            x: this.pip_position.x,
            y: this.pip_position.y,
            radius: 6,
            fill: 'deepskyblue',
            stroke: 'white',
            strokeWidth: 2,
            draggable: false,
            listening: true,
            visible: true,
            cursor: 'move',
          };
        }
        // br
        return {
          x: this.pip_position.x + this.pip_position.width,
          y: this.pip_position.y + this.pip_position.height,
          radius: 6,
          fill: 'deepskyblue',
          stroke: 'white',
          strokeWidth: 2,
          draggable: false,
          listening: true,
          visible: true,
          cursor: 'nwse-resize',
        };
      },

      handlePipHandleDown(e, which) {
        // start dragging a pip handle
        this.pipDragging = which;
        const pos = this.getRelativePointerPos(e);
        const left = this.pip_position.x;
        const top = this.pip_position.y;
        const right = this.pip_position.x + this.pip_position.width;
        const bottom = this.pip_position.y + this.pip_position.height;
        const startWidth = Math.max(1, right - left);
        const startHeight = Math.max(1, bottom - top);
        this._pipDragStart = {
          mouse: pos,
          left,
          top,
          right,
          bottom,
          aspect: startWidth / startHeight,
        };
        // prevent other handlers from firing
        e.cancelBubble = true;
      },
      handleMouseDown(e) {
        // disable drawing in pip mode
        if (this.konva_task === 'pip') {
          this.mode = null;
        }
        // pbp: start vertical pan when clicking inside top or bottom displayed panes
        if (this.konva_task === 'pbp') {
          const pos = this.getRelativePointerPos(e);
          const [mx, my] = this.snapToGrid ? this.snap_coordinates(pos[0], pos[1]) : [pos[0], pos[1]];
          // clicked inside top pane area -> pan top source y
          if (my >= 0 && my <= this.pbp_positions.height_top) {
            this.pbpDragging = 'top';
            this._pbpDragStart = { mouse: [mx, my], y_top: this.pbp_positions.y_top };
            e.cancelBubble = true;
            return;
          }
          // clicked inside bottom pane area -> pan bottom source y
          if (my > this.pbp_positions.height_top && my <= this.configKonva.height) {
            this.pbpDragging = 'bottom';
            this._pbpDragStart = { mouse: [mx, my], y_bottom: this.pbp_positions.y_bottom };
            e.cancelBubble = true;
            return;
          }
          // otherwise disable drawing interactions
          this.mode = null;
        }
        if (this.mode === 'move') return;
        if (this.mode === 'delete') {
          let [mx, my] = this.getRelativePointerPos(e);
          [mx, my] = this.snap_coordinates(mx, my);
          let minDist = Infinity;
          let closestIdx = -1;
          this.overlays.forEach((item, idx) => {
            if (item.type === 'text') {
              const textCfg = item;
              const fontSize = textCfg.fontSize || 20;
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
              const pts = item.points;
              if (pts && pts.length >= 4) {
                const dist = this.distanceToSegment(mx, my, pts[0], pts[1], pts[2], pts[3]);
                if (dist < minDist && dist <= this.hitTolerance) {
                  minDist = dist;
                  closestIdx = idx;
                }
              }
            }
          });
          if (closestIdx !== -1) {
            this.overlays.splice(closestIdx, 1);
          }
          return;
        }
        if (this.mode === 'text') {
          const pos = this.getRelativePointerPos(e);
          this.textInputPos = { x: pos[0], y: pos[1] };
          const stage = e.target.getStage();
          const containerRect = stage.container().getBoundingClientRect();
          this.textInputStagePos = {
            x: containerRect.left + pos[0],
            y: containerRect.top + pos[1]
          };
          this.textInput = '';
          this.textInputVisible = true;
          return;
        }
        this.isDrawing = true;
        const pos = this.getRelativePointerPos(e);
        if (this.mode === 'line') {
          this.currentLine = {
            points: [...pos, ...pos],
            stroke: '#0000ff',
            strokeWidth: 2,
            lineCap: 'round',
            lineJoin: 'round',
            type: 'line',
            cursor: 'pointer',
            opacity: 0,
          };
        } else if (this.mode === 'arrow') {
          this.currentLine = {
            points: [...pos, ...pos],
            pointerLength: 10,
            pointerWidth: 10,
            fill: '#0000ff',
            stroke: '#0000ff',
            strokeWidth: 2,
            lineCap: 'round',
            lineJoin: 'round',
            type: 'arrow',
            cursor: 'pointer',
            opacity: 0,
          };
        }
        if (this.currentLine) this.overlays.push(this.currentLine);
      },
      handleMouseMove(e) {
        // pip handle dragging (works regardless of mode when konva_task === 'pip')
        if (this.konva_task === 'pip' && this.pipDragging) {
          const pos = this.getRelativePointerPos(e);
          const [mx, my] = [pos[0], pos[1]]
          const start = this._pipDragStart;
          if (!start) return;
          const minSize = 10;
          // preserve aspect ratio from drag start
          const aspect = start.aspect || (start.right - start.left) / Math.max(1, (start.bottom - start.top));
          if (this.pipDragging === 'tl') {
            // dragging top-left: move the inner image by mouse delta, preserve original size
            const [startMouseX, startMouseY] = start.mouse;
            const dx = mx - startMouseX;
            const dy = my - startMouseY;
            [this.pip_position.x, this.pip_position.y] = this.snap_coordinates(start.left + dx, start.top + dy);

            this.pip_position.width = Math.round(start.right - start.left);
            this.pip_position.height = Math.round(start.bottom - start.top);
          } else if (this.pipDragging === 'br') {
            // dragging bottom-right: compute width from mouse.x and left, derive height from aspect
            let newRight = this.snap_coordinates(mx, 0)[0];
            let width = Math.max(minSize, newRight - start.left);
            let height = Math.max(minSize, Math.round(width / aspect));
            this.pip_position.x = Math.round(start.left);
            this.pip_position.y = Math.round(start.top);
            this.pip_position.width = Math.round(width);
            this.pip_position.height = Math.round(height);
          }
          return;
        }

        // pbp panning: update source offsets when dragging inside top/bottom panes
        if (this.konva_task === 'pbp' && this.pbpDragging) {
          const pos = this.getRelativePointerPos(e);
          const [mx, my] = this.snapToGrid ? this.snap_coordinates(pos[0], pos[1]) : [pos[0], pos[1]];
          const start = this._pbpDragStart;
          if (!start) return;
          const dy = my - start.mouse[1];
          if (this.pbpDragging === 'top') {
            let newYTop = start.y_top - dy;
            const imgH = this.imageObj?.height || this.configKonva.height;
            const maxTop = Math.max(0, imgH - this.pbp_positions.height_top);
            newYTop = Math.max(0, Math.min(maxTop, newYTop));
            this.pbp_positions.y_top = Math.round(newYTop);
          } else if (this.pbpDragging === 'bottom') {
            let newYBottom = start.y_bottom - dy;
            const imgH = this.imageObj?.height || this.configKonva.height;
            const bottomDisplayH = this.configKonva.height - this.pbp_positions.height_top;
            const maxBottom = Math.max(0, imgH - bottomDisplayH);
            newYBottom = Math.max(0, Math.min(maxBottom, newYBottom));
            this.pbp_positions.y_bottom = Math.round(newYBottom);
          }
          return;
        }

        if (this.mode === 'move' && this.selectedObject && this.draggingHandle) {
          const pos = this.getRelativePointerPos(e);
          const points = this.selectedObject.points;
          if (this.draggingHandle === 'start') {
            let [snapX, snapY] = this.snap_coordinates(pos[0], pos[1]);
            points[0] = snapX;
            points[1] = snapY;
          } else if (this.draggingHandle === 'end') {
            let [snapX, snapY] = this.snap_coordinates(pos[0], pos[1]);
            points[2] = snapX;
            points[3] = snapY;
          } else if (this.draggingHandle === 'middle' && this._dragStart) {
            // Move both endpoints by the mouse delta
            const [startX, startY] = this._dragStart.mouse;
            const dx = pos[0] - startX;
            const dy = pos[1] - startY;
            points[0] = this._dragStart.points[0] + dx;
            points[1] = this._dragStart.points[1] + dy;
            points[2] = this._dragStart.points[2] + dx;
            points[3] = this._dragStart.points[3] + dy;
          }
          return;
        }
        if (!this.isDrawing) return;
        const pos = this.getRelativePointerPos(e);
        const last = this.currentLine;
        if (last) {
          last.points = [last.points[0], last.points[1], pos[0], pos[1]];
        }
      },
      handleMouseUp(e) {
        if (this.mode === 'move') {
          this.draggingHandle = null;
          this._dragStart = null;
          // allow other logic to run
        }
        // clear pip dragging state as well
        if (this.pipDragging) {
          this.pipDragging = null;
          this._pipDragStart = null;
        }
        // clear pbp dragging state
        if (this.pbpDragging) {
          this.pbpDragging = null;
          this._pbpDragStart = null;
        }
        this.isDrawing = false;
        this.currentLine = null;
      },
      distanceToSegment(px, py, x1, y1, x2, y2) {
        const dx = x2 - x1;
        const dy = y2 - y1;
        if (dx === 0 && dy === 0) {
          return Math.hypot(px - x1, py - y1);
        }
        const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)));
        const projX = x1 + t * dx;
        const projY = y1 + t * dy;
        return Math.hypot(px - projX, py - projY);
      },
      handleSelect(objOrEvent) {
        if (this.mode !== 'move') return;
        if (objOrEvent && objOrEvent.evt) {
          const [mx, my] = this.getRelativePointerPos(objOrEvent);
          let minDist = Infinity;
          let closest = null;
          for (const item of this.overlays) {
            if (item.type === 'text') {
              // Check if click is inside text bounding box
              const textCfg = item;
              const fontSize = textCfg.fontSize || 20;
              let width = 0;
              try {
                const stage = objOrEvent.target.getStage();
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
              if (
                mx >= textCfg.x &&
                mx <= textCfg.x + width &&
                my >= textCfg.y &&
                my <= textCfg.y + height
              ) {
                minDist = 0;
                closest = item;
              }
              continue;
            }
            const pts = item.points;
            if (!pts || pts.length < 4) continue;
            const dist = this.distanceToSegment(mx, my, pts[0], pts[1], pts[2], pts[3]);
            if (dist < minDist && dist <= this.hitTolerance) {
              minDist = dist;
              closest = item;
            }
          }
          this.selectedObject = closest;
        } else {
          this.selectedObject = objOrEvent;
        }
      },
      handleHandleDown(e, which) {
        if (this.mode !== 'move') return;
        this.draggingHandle = which;
        if (which === 'middle') {
          // Store initial mouse and points for delta calculation
          const pos = this.getRelativePointerPos(e);
          this._dragStart = {
            mouse: pos,
            points: [...this.selectedObject.points],
          };
        }
        e.cancelBubble = true;
      },
      handleConfig(which) {
        if (!this.selectedObject) return {};
        const points = this.selectedObject.points;
        let x, y;
        let cursor = "default"
        if (which === 'start') {
          [x, y] = [points[0], points[1]];
          cursor = "crosshair"
        } else if (which === 'end') {
          [x, y] = [points[2], points[3]];
          cursor = "crosshair"
        } else if (which === 'middle') {
          x = (points[0] + points[2]) / 2;
          y = (points[1] + points[3]) / 2;
          cursor = "move"
        }
        return {
          x,
          y,
          radius: 6,
          fill: which === 'middle' ? 'orange' : 'red',
          stroke: 'white',
          strokeWidth: 2,
          draggable: false,
          listening: true,
          visible: true,
          cursor: cursor,
        };
      },
      confirmTextInput() {
        if (this.textInput.trim() !== '') {
          this.overlays.push({
            x: this.textInputPos.x,
            y: this.textInputPos.y,
            text: this.textInput,
            fontSize: 20,
            fill: '#000000',
            draggable: false,
            cursor: 'pointer',
            type: 'text',
            opacity: 0,
          });
        }
        this.textInputVisible = false;
        this.textInput = '';
      },
      handleTextDragEnd(e, textObj) {
        const pos = e.target.position();
        let [nx, ny] = [pos.x, pos.y];
        if (this.snapToGrid) {
          [nx, ny] = this.snap_coordinates(nx, ny);
          // ensure node snaps to final position
          e.target.position({ x: nx, y: ny });
        }
        textObj.x = nx;
        textObj.y = ny;
        if (this.selectedObject === textObj) {
          this.selectedObject.x = nx;
          this.selectedObject.y = ny;
        }
      },
      handleTextDragMove(e, textObj) {
        const pos = e.target.position();
        let [nx, ny] = [pos.x, pos.y];
        if (this.snapToGrid) {
          [nx, ny] = this.snap_coordinates(nx, ny);
          // update moving node to snapped position for visual consistency
          e.target.position({ x: nx, y: ny });
        }
        textObj.x = nx;
        textObj.y = ny;
        if (this.selectedObject === textObj) {
          this.selectedObject.x = nx;
          this.selectedObject.y = ny;
        }
      },
      onArrowLineColorChange(color) {
        if (!this.selectedObject) return;
        this.selectedObject.stroke = color;
        if (this.selectedObject.type === 'arrow') {
          this.selectedObject.fill = color;
        }
      },
      save_overlay() {
        // save the current overlay as an png and json description
        console.log("Saving overlays...");
        const stage = this.$refs.stageRef.getStage();
        let src = this.imageObj.src
        this.imageObj.src = ""
        console.log(this.imageObj)

        const dataURL = stage.toDataURL({ pixelRatio: 1 });
        this.imageObj.src = src
        console.log("Overlay saved as PNG:", dataURL);

      },
      async perform_update_overlays_intern(newVal) {
        const conn = await getCONN();
        let settings = {};
        settings[this.cam] = newVal;
        if(this.cam == null || newVal.length == 0) {
          settings = {};
        }
        settings = JSON.stringify(settings);
        conn.request("cam_settings.set_temporary_settings", settings, { timeout: 1000 }).then((response) => {
          console.log("Saved temporary settings:", response.string())
        }).catch((err) => {
          console.error("Temporary settings error:", err)
        })
        return;
      }
    },
    mounted() {
      const img = new Image();
      img.src = strasseImg;
      img.onload = () => {
        this.$refs.stageRef.getStage().draw();
      };
      this.imageObj = img
      //window.imageObj = this.imageObj
      //console.log(img);
    },
    async beforeUnmount() {
      const conn = await getCONN();
      let settings = JSON.stringify({});
      conn.request("cam_settings.set_temporary_settings", settings, { timeout: 1000 }).then((response) => {
        console.log("Saved temporary settings:", response.string())
      }).catch((err) => {
        console.error("Temporary settings error:", err)
      })
      return;
		},
    watch: {
      snapToGrid(val) {
        this.grid_size = val ? 10 : 1;
      },
      textInputVisible(val) {
        if (val) {
          setTimeout(() => {
            if (this.$refs.textInputRef) this.$refs.textInputRef.focus();
          }, 0);
        }
      },
      pip_position: {
        async handler(newVal) {
          const conn = await getCONN();
          let settings = JSON.stringify(newVal);
          conn.request("cam_settings.set_temporary_settings", settings, { timeout: 1000 }).then((response) => {
            console.log("Saved temporary settings:", response.string())
          }).catch((err) => {
            console.error("Temporary settings error:", err)
          })
          return;
        },
        deep: true
      },
      pbp_positions: {
        async handler(newVal) {
          const conn = await getCONN();
          let settings = JSON.stringify(newVal);
          conn.request("cam_settings.set_temporary_settings", settings, { timeout: 1000 }).then((response) => {
            console.log("Saved temporary settings:", response.string())
          }).catch((err) => {
            console.error("Temporary settings error:", err)
          })
          return;
        },
        deep: true
      },
      overlays_intern: {
        async handler(newVal) {
          // call perform_update_overlays_intern(newVal) every 50ms at most
          const max_delay = 100;
          const now = Date.now();
          if (now - this.last_update_overlays_intern > max_delay) {
            this.last_update_overlays_intern = now;
            await this.perform_update_overlays_intern(newVal);
          } else {
            clearTimeout(this._overlayUpdateTimeout);
            this._overlayUpdateTimeout = setTimeout(async () => {
              this.last_update_overlays_intern = Date.now();
              await this.perform_update_overlays_intern(newVal);
            }, max_delay - (now - this.last_update_overlays_intern));
          }
        },
        deep: true
      },
    }
  };
</script>

<style scoped>
  h1 {
    @apply text-white;
  }
</style>