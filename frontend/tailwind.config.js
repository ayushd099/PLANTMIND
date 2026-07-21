/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#12151A",
        panel: "#191D23",
        panel2: "#1F242B",
        border: "#2B3138",
        borderBright: "#3A424C",
        amber: "#F2A93B",
        amberDim: "#8A6425",
        teal: "#3FA7D6",
        green: "#6FCF97",
        red: "#E5636B",
        text: "#ECE9E2",
        muted: "#8B9099",
        faint: "#565D66",
      },
      fontFamily: {
        display: ["'Space Grotesk'", "sans-serif"],
        sans: ["'IBM Plex Sans'", "sans-serif"],
        mono: ["'IBM Plex Mono'", "monospace"],
      },
    },
  },
  plugins: [],
}
