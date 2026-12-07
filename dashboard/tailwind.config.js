/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#070b10",
          900: "#0c1219",
          800: "#141c26",
          700: "#1c2733",
        },
        mist: "#c5d0db",
        foam: "#e8eef4",
        teal: {
          DEFAULT: "#2ec4b6",
          dim: "#1a9e92",
        },
        amber: {
          DEFAULT: "#f0a202",
          dim: "#c48402",
        },
        coral: "#e76f51",
      },
      fontFamily: {
        display: ['"Sora"', "system-ui", "sans-serif"],
        body: ['"Source Sans 3"', "system-ui", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 0 0 1px rgba(197, 208, 219, 0.08)",
      },
    },
  },
  plugins: [],
};
