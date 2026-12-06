/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0f172a",
        navy: "#1e40af",
        background: "#f8fafc",
        white: "#ffffff",
        surface: "#ffffff",
        "surface-secondary": "#f1f5f9",
        blue: "#2563eb",
        "blue-deep": "#1d4ed8",
        "blue-light": "#eff6ff",
        "blue-text": "#1e40af",
        orange: "#c65a2e",
        "orange-deep": "#a9471f",
        "orange-light": "#fff1e8",
        muted: "#475569",
        border: "#e2e8f0",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "sans-serif"],
        serif: ["var(--font-editorial)", "serif"],
      },
      spacing: {
        1: "0.25rem",
        2: "0.5rem",
        3: "0.75rem",
        4: "1rem",
        5: "1.25rem",
        6: "1.5rem",
        8: "2rem",
        10: "2.5rem",
        12: "3rem",
        16: "4rem",
        20: "5rem",
        24: "6rem",
      },
      maxWidth: {
        prose: "65ch",
        editorial: "720px",
        container: "1200px",
      },
    },
  },
  plugins: [],
};
