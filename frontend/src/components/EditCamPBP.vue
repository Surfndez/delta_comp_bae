<template>
	<div class="p-4">
		<div class="flex">
			<HIcon name="PencilSquareIcon" class="h-8 text-white" />
			<h1 class="mt-0 ml-2">Edit Cam PBP</h1>
		</div>
		<p class="mt-2">Here you can edit the PBP (picture by picture) settings.</p>

		<h2>PBP Settings Management</h2>
		<div class="mb-2">
			<button @click="loadPBPSettings" class="mt-2 mr-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">Load from device</button>
			<button @click="savePBPSettings" class="mt-2 mr-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">Save to device</button>
			<button @click="exportPBPSettings" class="mt-2 mr-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">Export to Laptop</button>
			<button @click="importPBPSettings" class="mt-2 mr-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">Import from Laptop</button>
		</div>


		<h2>Camera Selection</h2>
		<div class="grid grid-cols-2 gap-y-2 w-fit">
			<p class="self-center">Upper Camera</p>
			<div class="listbox">
				<Listbox v-model="main_camera">
					<ListboxButton class="button relative ui-open:rounded-bl-none ui-open:bg-none ui-open:bg-btn_dark">
						<span class="flex">
							{{ main_camera }}
							<HIcon name="ChevronUpDownIcon" class="h-5 w-5" aria-hidden="true"/>
						</span>
					</ListboxButton>
					<ListboxOptions v-slot="{ active, selected }" class="z-20 rounded-tl-none absolute overflow-auto rounded-md">
						<ListboxOption
							v-for="cam in available_cams"
							:value="cam"
							:key="cam"
						>
							{{ cam }}
						</ListboxOption>
					</ListboxOptions>
				</Listbox>
			</div>
			<p class="self-center">Lower Camera</p>
			<div class="listbox">
				<Listbox v-model="sub_camera">
					<ListboxButton class="button relative ui-open:rounded-bl-none ui-open:bg-none ui-open:bg-btn_dark">
						<span class="flex">
							{{ sub_camera }}
							<HIcon name="ChevronUpDownIcon" class="h-5 w-5" aria-hidden="true"/>
						</span>
					</ListboxButton>
					<ListboxOptions v-slot="{ active, selected }" class="z-20 rounded-tl-none absolute overflow-auto rounded-md">
						<ListboxOption
							v-for="cam in available_cams"
							:value="cam"
							:key="cam"
						>
							{{ cam }}
						</ListboxOption>
					</ListboxOptions>
				</Listbox>
			</div>
		</div>

		<div>
			<KonvaEdit class="mt-2" konva_task="pbp" ref="konva_edit" />
			<img src="http://bae-new:8888/video" style="position: relative; top: -720px; z-index: -1" />
		</div>

		<Dialog :open="error_message!=''" class="relative z-50">
			<div class="fixed inset-0 flex w-screen items-center justify-center p-4 bg-black/50">
				<DialogPanel class="w-full max-w-md rounded-xl bg-gray-800 p-4">
					<DialogTitle>Import Error</DialogTitle>
					<DialogDescription>
						There was an error during importing the PBP settings:
					</DialogDescription>

					<p class="text-red-200 mt-2">
						{{ error_message }}
					</p>
					<p v-if="error_message.includes('Validation error')" class="mt-2">
						The content of the imported file does not match the expected format. Maybe you picked the wrong file?
					</p>

					<button class="mt-4" @click="() => {error_message=''}">Close</button>
				</DialogPanel>
			</div>
		</Dialog>



	</div>
</template>

<script>
	import { ref, reactive, computed, onMounted } from 'vue';
	import HIcon from '@/components/HIcon.vue';
	import strasseImg from '@/assets/strasse_720p.jpeg';
	import {
		Dialog,
		DialogPanel,
		DialogTitle,
		DialogDescription,
		Listbox,
		ListboxButton,
		ListboxOptions,
		ListboxOption,
		Switch,
	} from '@headlessui/vue';
	import KonvaEdit from '@/components/KonvaEdit.vue';

	import getCONN from '@/nats_connection.js';

	export default {
		components: {
			KonvaEdit,
			Dialog,
			DialogPanel,
			DialogTitle,
			DialogDescription,
			Listbox,
			ListboxButton,
			ListboxOptions,
			ListboxOption,
			HIcon,
		},
		data() {
			return {
				error_message: "",
				frame_url_element: null,
				main_camera: null,
				sub_camera: null,
				available_cams: [],
			}
		},
		async mounted () {
			const conn = await getCONN();
			conn.request("cam_streaming.get_video_nodes", "", { timeout: 1000 }).then((response) => {
				response = response.string()
				console.log("Got cam video nodes:", response)
				response = JSON.parse(response)
				this.available_cams = response
				this.main_camera = this.available_cams[0]
				this.sub_camera = this.available_cams[1]
			}).catch((err) => {
				console.error("Overlay error:", err)
			})

			while(this.available_cams.length==0) {
				await new Promise(resolve => setTimeout(resolve, 100));
			}  // Wait until available_cams is populated


			await this.loadPBPSettings();
			// Subscribe to cam stream
			this.cam_stream_subscription = conn.subscribe("cam_streaming.stream_frame.0", {
				callback: (err, msg) => {
					if (err) {
						console.error("Error receiving message:", err)
						return
					}
					//console.log("Received cam message:", msg)
					let data = msg.string()
					data = JSON.parse(data)
					//console.log("Decoded cam data:", data)
					if (this.frame_url_element != null) {
						URL.revokeObjectURL(this.frame_url_element)
					} else {
						console.log("No previous frame URL to revoke")
					}
					let blob = this.base64ToBlob(data["frame"], "image/jpeg")
					this.frame_url_element = URL.createObjectURL(blob)
					if (!this.$refs.konva_edit) {
						return
					}
					this.$refs.konva_edit.imageObj.src = this.frame_url_element
				},
			})
		},
		beforeUnmount() {
			if (this.cam_stream_subscription) {
				this.cam_stream_subscription.unsubscribe()
				this.cam_stream_subscription = null
			}
		},
		methods: {
			base64ToBlob(base64, mime) {
				const byteChars = atob(base64);
				const byteNumbers = new Array(byteChars.length);
				for (let i = 0; i < byteChars.length; i++) {
					byteNumbers[i] = byteChars.charCodeAt(i);
				}
				const byteArray = new Uint8Array(byteNumbers);
				return new Blob([byteArray], {type: mime});
			},
			async loadPBPSettings() {
				const conn = await getCONN();
				conn.request("cam_settings.get_cam_pbp_settings", "", { timeout: 1000 }).then((response) => {
					response = response.string()
					console.log("Got cam PBP settings:", response)
					response = JSON.parse(response)
					this.$refs.konva_edit.pbp_positions = response
					this.main_camera = response.main_cam
					this.sub_camera = response.sub_cam
				}).catch((err) => {
					console.error("PBP error:", err)
				})

				let message = JSON.stringify({"stream": "pbp"});
				conn.request("cam_streaming.subscribe_cam_stream", message, { timeout: 1000 }).then((response) => {
					response = response.string()
					console.log("Got subscribe_cam_stream (raw):", response)
				}).catch((err) => {
					console.error("subscribe_cam_stream error:", err)
				})
				return;
			},
			async savePBPSettings() {
				const conn = await getCONN();
				let settings = this.$refs.konva_edit.pbp_positions;
				settings = JSON.stringify(settings);
				conn.request("cam_settings.set_cam_pbp_settings", settings, { timeout: 1000 }).then((response) => {
					console.log("Saved PBP settings:", response.string())
				}).catch((err) => {
					console.error("PBP error:", err)
				})
				return;
			},
			exportPBPSettings() {
				let dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(this.$refs.konva_edit.pbp_positions));
				let dlAnchorElem = document.createElement('a');
				dlAnchorElem.setAttribute("href", dataStr);
				dlAnchorElem.setAttribute("download", "cam_pbp_settings.json");
				dlAnchorElem.click();
			},
			importPBPSettings() {
				let fileInput = document.createElement('input');
				fileInput.type = 'file';
				fileInput.accept = '.json,application/json';
				fileInput.onchange = this.importPBPSettingsFile;
				fileInput.click();
			},
			async importPBPSettingsFile(event) {
				let file = event.target.files[0];
				if (!file) {
					return;
				}
				let reader = new FileReader();
				reader.onload = async (e) => {
					let contents = e.target.result;
					try {
						let json = JSON.parse(contents);
						const conn = await getCONN();
						conn.request("cam_settings.validate_pbp_settings", contents, { timeout: 1000 }).then((response) => {
							let erg = JSON.parse(response.string())
							if (erg.success == false) {
								//console.log("Error in PBP settings: " + erg.message)
								this.error_message = erg.message;
								return;
							}
							this.$refs.konva_edit.pbp_positions = json;
							console.log("Loaded PBP settings:", json)
						}).catch((err) => {
							console.error("PBP import error:", err)
						})
					} catch (err) {
						console.error("Error parsing JSON:", err);
					}
				};
				reader.readAsText(file);
			}
		},
		watch: {
			async main_camera(new_cam, old_cam) {
				this.$refs.konva_edit.pbp_positions.main_cam = new_cam;
			},
			async sub_camera(new_cam, old_cam) {
				this.$refs.konva_edit.pbp_positions.sub_cam = new_cam;
			}
		}
	}

</script>

<style scoped>
	h1 {
		@apply text-white;
	}
</style>