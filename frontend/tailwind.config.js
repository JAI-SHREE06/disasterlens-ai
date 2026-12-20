/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#071226",
          900: "#0B1B3A",
          800: "#152C57",
          700: "#1E3B70",
        },
        brand: {
          orange: "#FF7A1A",
          cyan: "#22D3EE",
        },
        status: {
          green: "#34D399",
          amber: "#FBBF24",
          red: "#F43F5E",
          violet: "#8B5CF6",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
