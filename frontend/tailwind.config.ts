import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: "#4F46E5",
        accent: "#EA580C",
        ink: "#1E1B4B",
        canvas: "#EEF2FF",
      },
      fontFamily: {
        heading: ["Baloo 2", "sans-serif"],
        body: ["Comic Neue", "sans-serif"],
      },
      boxShadow: {
        card: "0 4px 18px rgba(30, 27, 75, 0.08)",
      },
    },
  },
  plugins: [],
} satisfies Config;
