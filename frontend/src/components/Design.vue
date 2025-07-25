<template>
	<div class="flex max-w-[1800px]">
		<div class="flex-1 grid grid-cols-2 gap-4 mr-4">
			<div class="container">
				<h1 class="text-center">Basic Design</h1>
				<p>
					These are the design basics:<br>
					<br>
					Default text color: gray-50<br>
					De-emphasised text-color: gray-200<br>
					Breadcrump: header, all elements gray-200, active element: gray-50<br>
					Main Background: background: gray-900, gaps between containers: gap-4<br>
					Containers: background: gray-800, rounded: 15px, padding: p-2<br>
				</p>
			</div>
			
			<div class="flex flex-col">
			<div class="container">
				<h1 class="text-center">Disk usage</h1>
			</div>

			<div class="container mt-4 grow">
				<h1 class="text-center">Temperature</h1>
			</div>
			</div>

			<div class="container">
				<h1 class="text-center">Basic elements</h1>

				<h2>Buttons</h2>
				<button>This is a button</button><br>
				<button class="mt-2" disabled>Button, disabled</button><br>
				<button class="mt-2 bg-btn_light" >Button, hovered</button><br>

				<h2>Input elements</h2>
				<input class="mt-2 bg-gray-900 border-[1px] border-btn_dark" value="Input element" /><br>

				<h2>Numeric input</h2>
				<div class="numeric-input flex val">
					<button class="l">
						<HIcon name="MinusIcon" class="h-5 w-5" aria-hidden="true"/>
					</button>
					<input style="width: 70px" type="number" value="42">
					<button class="r">
						<HIcon name="PlusIcon" class="h-5 w-5" aria-hidden="true"/>
					</button>
				</div>

				<h2>Dropdown</h2>
				<div class="listbox">
					<Listbox v-model="cam" >
						<ListboxButton class="button relative ui-open:rounded-bl-none ui-open:bg-none ui-open:bg-btn_dark">
							<span class="flex">
								{{ cam }}
								<HIcon name="ChevronUpDownIcon" class="h-5 w-5" aria-hidden="true"/>
							</span>
						</ListboxButton>
						<ListboxOptions v-slot="{ active, selected }" class="z-20 rounded-tl-none absolute overflow-auto rounded-md">
							<ListboxOption value="Cam1" key="Cam1">Cam1</ListboxOption>
							<ListboxOption value="Cam2" key="Cam2">Cam2</ListboxOption>
							<ListboxOption value="Cam3" key="Cam3">Cam3</ListboxOption>
						</ListboxOptions>
					</Listbox>
				</div>

				<h1>Tabs</h1>
				<TabGroup>
					<TabList as="div" class="tab-list border-b-2 border-gray-700">
						<Tab  as="template" v-slot="{ selected }">
							<button	style="position: relative; top: 2px; background-image: none; background-color: unset;" class="font-semibold hover:text-gray-50 hover:border-b-2 hover:border-gray-50" :class="[selected ? 'border-btn_dark border-b-2 hover:border-white text-gray-50' : 'text-gray-200']">
								Option 1
							</button>
						</Tab>
						<Tab  as="template" v-slot="{ selected }">
							<button	style="position: relative; top: 2px; background-image: none; background-color: unset;" class="font-semibold hover:text-gray-50 hover:border-b-2 hover:border-gray-50" :class="[selected ? 'border-btn_dark border-b-2 hover:border-white text-gray-50' : 'text-gray-200']">
								Option 2
							</button>
						</Tab>
					</TabList>
					<TabPanels>
						<TabPanel>
							<div class="mt-2 docs">
								Option 1
							</div>
						</TabPanel>
						<TabPanel>
							<div class="mt-2 docs">
								Option2
							</div>
						</TabPanel>
					</TabPanels>
				</TabGroup>
			</div>

			<div class="container">
				<h1 class="text-center">Memory usage</h1>
			</div>
		</div>
		
		<div class="flex-none w-96 container">
			<h1 class="text-center">General Information</h1>
			<div class="key-value-grid">

				<label>Header</label>
				<p>At the top</p>
				<hr>

				<label>Navigation</label>
				<p>On the left</p>
				<hr>

				<label>Logo</label>
				<p>Top right</p>
				<hr>

				<label>Last Element</label>
				<p>Without separator below it</p>

			</div>
		</div>
	</div>
</template>

<script setup>
	import HIcon from '@/components/HIcon.vue'

	import {
		Listbox,
		ListboxButton,
		ListboxOptions,
		ListboxOption,
		Switch,
		TabGroup, TabList, Tab, TabPanels, TabPanel,
	} from '@headlessui/vue'
</script>

<script>
  export default {
    data() {
      return {
        cam: "Cam1"
      }
    }
  }
</script>

<style scoped>

	.key-value-grid {
		@apply grid gap-x-2 gap-y-4 grid-flow-row content-center text-gray-200;
		grid-template-columns: minmax(125px, auto) minmax(100px, 1fr);
	}

	.key-value-grid p {
		@apply text-gray-50 text-right;
	}

	hr {
		@apply col-span-2 h-[2px] border-0 mt-0;
	}

	label {
		display: inline-flex;
		align-items: center;
	}

	progress::-webkit-progress-bar {
		background-color: #5ac45d;
	}


	.numeric-input input {
		@apply text-center z-10;
		border-radius: 0;
		background-color: #1c7af9;
		-moz-appearance: textfield;
	}
	.numeric-input input:disabled {
		@apply bg-gray-500;
	}
	.numeric-input input::-webkit-outer-spin-button, .numeric-input input::-webkit-inner-spin-button {
		-webkit-appearance: none;
		margin: 0;
	}

	.numeric-input button {
		padding: 4px;
	}
	.numeric-input .l {
		border-top-right-radius: 0px;
		border-bottom-right-radius: 0px;
	}
	.numeric-input .r {
		border-top-left-radius: 0px;
		border-bottom-left-radius: 0px;
	}

</style>
