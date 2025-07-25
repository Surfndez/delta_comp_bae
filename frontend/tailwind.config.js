/** @type {import('tailwindcss').Config} */
const defaultTheme = require('tailwindcss/defaultTheme')

/*
const fleet = {
  100: "",
  200: "#bcbfe0",
  300: "",
  400: "#8487a3",
  500: "",
  600: "#41415b",
  700: "#37394f",
  800: "#27293d",
  900: "#1e1e2e",
}*/


export default {
  content: [
    './**/*.{html,vue}',
  ],
  theme: {
    extend: {
      colors: {
        /*navy : {
          100: "#e6e7ff",
          200: "#d7d8ff",
          300: "#c2c4ea",
          400: "#9c9ec3",
          500: "#7a7c9f",
          600: "#535677",
          700: "#414464",
          750: "#313553",
          800: "#222744",
          850: "#111235",
          900: "#000123",
        },*/
        blue: {
          100: "#bce0ff",
          200: "#8eceff",
          300: "#5abaff",
          400: "#2daaff",
          500: "#009bff",
          600: "#0e8bff",
          700: "#1c78f9",
          800: "#2266e6",
          900: "#2844c7",
        },
        lightblue: {
          50: "#E3F8FF",
          100: "#B3ECFF",
          200: "#81DEFD",
          300: "#5ED0FA",
          400: "#40C3F7",
          500: "#2BB0ED",
          600: "#1992D4",
          700: "#127FBF",
          800: "#0B69A3",
          900: "#035388",
        },
        gray: {
          50: "#EAEBF3",
          100: "#D0D1DF",
          200: "#B4B5C9",
          300: "#8C8EA9",
          350: "#8284A6",
          400: "#7D7FA4",
          500: "#585A8C",
          600: "#323569",
          700: "#232559",
          800: "#111335",
          900: "#010123",
        },
        purple: {
          50: "#F2EBFE",
          100: "#DAC4FF",
          200: "#B990FF",
          300: "#A368FC",
          400: "#9446ED",
          500: "#8719E0",
          600: "#7A0ECC",
          700: "#690CB0",
          800: "#580A94",
          900: "#44056E",
        },
        pink: {
          50: "#FFE3EC",
          100: "#FFB8D2",
          200: "#FF8CBA",
          300: "#F364A2",
          400: "#E8368F",
          500: "#DA127D",
          600: "#BC0A6F",
          700: "#A30664",
          800: "#870557",
          900: "#620042",
        },
        red: {
          50: "#FFE3E3",
          100: "#FFBDBD",
          200: "#FF9B9B",
          300: "#F86A6A",
          400: "#EF4E4E",
          500: "#E12D39",
          600: "#CF1124",
          700: "#AB091E",
          800: "#8A041A",
          900: "#610316",
        },
        yellow: {
          50: "#FFFBEA",
          100: "#FFF3C4",
          200: "#FCE588",
          300: "#FADB5F",
          400: "#F7C948",
          500: "#F0B429",
          600: "#DE911D",
          700: "#CB6E17",
          800: "#B44D12",
          900: "#8D2B0B",
        },
        green: {
          50: "#E3F9E5",
          100: "#C1F2C7",
          200: "#91E697",
          300: "#51CA58",
          400: "#31B237",
          500: "#18981D",
          600: "#0F8613",
          700: "#0E7817",
          800: "#07600E",
          900: "#014807",
        },
        //pri: fleet,
        btn_dark: "#1c78f9",
        /*btn_light: "#2daaff",*/
        /*btn_dark: "#127FBF",*/
        btn_light: "#2daaff",
      },
      fontFamily: {
        sans: ['"Proxima Nova"', ...defaultTheme.fontFamily.sans],
        mono: ['"RobotoMono"'],
      },
    },
  },
  safelist: [
  ],
  plugins: [
    require('@headlessui/tailwindcss')({ prefix: 'ui' }),
  ],
  variants: {
    extend: {
      textColor: ["group-hover"],
      borderWidth: ["group-hover"],
      backgroundColor: ["group-hover"],
    }
  },
}

