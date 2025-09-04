<template>
  <div class="p-4">
    <div class="flex">
      <HIcon name="PencilSquareIcon" class="h-8 text-white" />
      <h1 class="mt-0 ml-2">Edit Cam PBP</h1>
    </div>
    <p class="mt-2">Here you can edit the overlay for each camera.</p>
    <KonvaEdit konva_task="pbp" />

  </div>
</template>

<script>
  import { ref, reactive, computed, onMounted } from 'vue';
  import HIcon from '@/components/HIcon.vue';
  import strasseImg from '@/assets/strasse_720p.jpeg';
  import { Switch } from '@headlessui/vue';
  import KonvaEdit from '@/components/KonvaEdit.vue';

  import getCONN from '@/nats_connection.js';

  export default {
    components: { KonvaEdit },
    /*setup() {
      onMounted(async () => {
        const conn = await getCONN();
        console.log("NATS connection in EditCamPBP:", conn);
        conn.request("cam_settings.get_cam_pip_settings", "", { timeout: 1000 }).then((response) => {
          console.log("Got cam PBP settings:", response)
          response = response.string()
          console.log("PBP response:", response)
        }).catch((err) => {
          console.error("PBP error:", err)
        })
        //console.log(conn.status())
        return;
      })
    }*/
  }

</script>

<style scoped>
  h1 {
    @apply text-white;
  }
</style>