<template>
  <header class="float">
    <svg style="width:0;height:0;position:absolute;" aria-hidden="true" focusable="false">
      <linearGradient id="pcb-gradient" x2="1" y2="1">
        <stop offset="0%" stop-color="#1c7af9" />
        <stop offset="100%" stop-color="#28cbea" />
      </linearGradient>
    </svg>
    <img class="w-[160px] h-8 float-left mt-0" style="object-fit: contain;" src="/EdgeControl-White_flat.png" />
    <template v-if="$route.path in link_names">
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">EdgeControl / {{ link_names[$route.path].slice(0, -1).join(" / ") }} / </span>
        <span class="text-gray-50">{{ link_names[$route.path].slice(-1)[0] }}</span>
      </p>
    </template>
    <template v-else-if="Object.keys($route.params).length && Object.keys($route.params)[0] != 'pathMatch'">
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">EdgeControl / {{ $route.name }} / </span>
        <span class="text-gray-50">{{ Object.values($route.params)[0] }}</span>
      </p>
    </template>
    <template v-else>
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">EdgeControl / </span><span class="text-gray-50">{{ $route.name }}</span></p>
    </template>
    <img class="float-right h-8" src="/pcb-arts_white.svg" />
  </header>
  <div class="content">
    <nav>
      <hr>
      <ul>
        <li>
          <router-link class="group router-link" to="/">
            <div class="router-button">
              <HIcon name="Squares2X2Icon" />
              <div class="p-div">
                <p class="router-p"><span>Dashboard</span></p>
              </div>
            </div>
          </router-link>
        </li>
      </ul>
      <div class="grow"></div>
      <a href="/login" class="ml-2">Logout</a>
    </nav>
    <main>
      <router-view />
    </main>
  </div>
</template>

<script setup>
  import HIcon from '@/components/HIcon.vue'

</script>

<!-- MARK: Route names
-->
<script>
  export default {
    data() {
      return {
        link_names: {
          "/apps/code_server": ["Apps", "Code Server"],
          "/apps/delay_dummy": ["Apps", "Delay Dummy"],
          "/apps/fpd_link_iii": ["Apps", "FPD-Link III"],
          "/apps/l4t_ml": ["Apps", "NVIDIA L4T ML Tools"],
          "/apps/nvidia_jetpack": ["Apps", "NVIDIA Jetpack"],
          "/apps/wago_modbus": ["Apps", "WAGO Modbus"],
          "/apps/allied_vision": ["Apps", "Allied Vision"],
          "/apps/python_tools": ["Apps", "Python Tools"],
          "/apps/basler": ["Apps", "Basler"],
          "/apps/gmsl2": ["Apps", "GMSL2"],
          "/apps/vision_components": ["Apps", "Vision Components"],
        }
      }
    }
  }
</script>

<!-- MARK: CSS
-->
<style scoped>
  header {
    @apply p-6 pl-0 h-20 text-gray-50 bg-gray-800;
  }

  .content {
    /*@apply mt-20;/**/
    @apply flex;
    position: absolute;
    min-height: 100vh;
    min-width: 100vw;
    top: 0;
  }

  nav {
    /* mt-20 eq header h-20 */
    @apply flex flex-col mt-20 p-2;
    @apply bg-gray-800;
    width: 160px;
    min-width: 160px;
  }

  hr {
    @apply h-[2px] border-0 mt-0 bg-gray-700;
    position: relative;
    top: -0.5rem;
  }

  main {
    /* mt-20 eq header h-20 */
    @apply float-left p-4 mt-20 grow;
  }

  li {
    /*@apply my-2 mx-1 text-gray-200 hover:text-white active:bg-btn_dark;
    @apply fill-gray-200 hover:fill-white;*/
  }
/*
  .router-link-active .router-button, .subelement-active .router-button {
    @apply mb-1 pb-1 text-white fill-white;
  }

  .router-link-active .router-button p, .subelement-active .router-button p {
    @apply font-semibold bg-gradient-to-r from-btn_dark to-btn_light ;
  }

  .router-link-active .router-button p span{
    @apply mb-0.5;
  }

  .router-link .router-button p, .subelement-active .router-button p {
    @apply group-hover:bg-white bg-black;
  }

  .router-link .router-button p span{
    @apply group-hover:bg-navy-500 hover:text-green-500 group-hover:text-red-500 group-hover:border-4 group-hover:border-white group-hover:mb-0.5;
  }



  .router-button {
    @apply bg-gray-800 flex p-2 w-full text-center items-center;
  }

  .router-button svg {
    @apply mr-2;
    min-width: 22px;
    max-width: 22px;
  }

  .router-p {
    display: inline-flex;
    align-items: center;
  }
*/

  /* style colors in menu */
  .p-div {
    @apply pb-[3px] mt-[3px] bg-gray-800;
    @apply group-hover:bg-gray-50;
  }

  .router-button p, .router-button svg {
    @apply bg-gray-800 text-gray-200;
    @apply group-hover:text-gray-50;
  }

  .router-link-active .router-button .p-div, .subelement-active .router-button .p-div {
    @apply bg-gradient-to-r from-btn_dark to-btn_light;
  }

  .router-link-active .router-button .p-div p, .router-link-active .router-button svg {
    @apply text-gray-50;
  }

  .subelement-active .router-button .p-div p, .subelement-active .router-button svg {
    @apply text-gray-50;
  }

  .router-button svg {
    @apply mr-2;
  }

  /* style element placement in menu */
  .router-button {
    @apply flex p-2 w-full text-center items-center;
  }

  .router-p {
    display: inline-flex;
    align-items: center;
    @apply font-semibold pt-1;
  }

  /* end menu style */

  svg {
    @apply h-[40px] my-[5px];
    max-width: 90px;
  }

</style>