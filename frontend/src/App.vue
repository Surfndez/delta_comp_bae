<template>
  <header class="float">
    <svg style="width:0;height:0;position:absolute;" aria-hidden="true" focusable="false">
      <linearGradient id="pcb-gradient" x2="1" y2="1">
        <stop offset="0%" stop-color="#1c7af9" />
        <stop offset="100%" stop-color="#28cbea" />
      </linearGradient>
    </svg>
    <!--img class="w-[160px] h-8 float-left mt-0" style="object-fit: contain;" src="/EdgeControl-White_flat.png" /-->
    <p class="w-[160px] h-8 float-left mt-0 text-2xl text-center text-white font-bold" style="object-fit: contain;">BAE</p>
    <template v-if="$route.path in link_names">
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">{{ link_names[$route.path].slice(0, -1).join(" / ") }} / </span>
        <span class="text-gray-50">{{ link_names[$route.path].slice(-1)[0] }}</span>
      </p>
    </template>
    <template v-else-if="Object.keys($route.params).length && Object.keys($route.params)[0] != 'pathMatch'">
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">{{ $route.name }} / </span>
        <span class="text-gray-50">{{ Object.values($route.params)[0] }}</span>
      </p>
    </template>
    <template v-else>
      <p class="font-bold float-left text-2xl ml-4">
        <span class="text-gray-200">Settings / </span><span class="text-gray-50">{{ $route.name }}</span></p>
    </template>
    <!--img class="float-right h-8" src="/pcb-arts_white.svg" /-->
    <p class="h-8 float-right mt-0 text-2xl text-center text-white font-bold" style="object-fit: contain;">RS Periscope 2.0</p>
  </header>
  <div class="content">
    <nav>
      <hr>
      <p class="text-white text-l font-semibold mt-2 mb-1 ml-2">Camera Settings</p>
      <ul>
        <li>
          <router-link class="group router-link" to="/">
            <div class="router-button">
              <HIcon name="PhotoIcon" />
              <div class="p-div">
                <p class="router-p"><span>Overlays</span></p>
              </div>
            </div>
          </router-link>
        </li>
        <li>
          <router-link class="group router-link" to="/config/cam_pip">
            <div class="router-button">
              <HIcon name="ArrowsPointingOutIcon" />
              <div class="p-div">
                <p class="router-p"><span>PIP</span></p>
              </div>
            </div>
          </router-link>
        </li>
        <li>
          <router-link class="group router-link" to="/config/cam_pbp">
            <div class="router-button">
              <HIcon name="CodeBracketSquareIcon" class="rotate-90"/>
              <div class="p-div">
                <p class="router-p"><span>PBP</span></p>
              </div>
            </div>
          </router-link>
        </li>
      </ul>
      <div class="grow"></div>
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
          "/": ["Settings", "Camera Overlays"],
          "/config/cam_pbp": ["Settings", "Camera Settings PBP"],
          "/config/cam_pip": ["Settings", "Camera Settings PIP"],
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

  /*.router-button svg {
    @apply mr-2;
  }*/

  .router-button div {
    @apply ml-2;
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
    @apply h-[30px] min-w-[30px];
    max-width: 90px;
  }

</style>