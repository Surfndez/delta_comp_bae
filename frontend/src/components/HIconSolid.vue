<template>
	<component :is="icons[name]" />
</template>


<script>
import * as icons from '@heroicons/vue/20/solid';


export default {
  data() {
    return {
      isLoaded: false,
      icons: icons,
    };
  },
  props: {
    name: String,
  },
  mounted() {
    this.isLoaded = true;
  },
};

</script>