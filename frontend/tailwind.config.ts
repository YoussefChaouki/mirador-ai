import type { Config } from "tailwindcss";

// Trail-sign palette: black on yellow, with white for reading. Severity
// colours appear only on severity marks, always next to a word or a count.
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        sign: { DEFAULT: "#ffc800", deep: "#f0b800" },
        ink: { DEFAULT: "#141414", soft: "#5a5a56" },
        rule: "#d6d6d2",
        sev: {
          critical: "#a8001c",
          high: "#e2500b",
          medium: "#e0a100",
          low: "#8796a1",
        },
      },
      fontFamily: {
        sans: ["Overpass Variable", "Overpass", "Arial", "sans-serif"],
      },
      fontSize: {
        title: ["clamp(2.375rem, 5vw, 4.25rem)", { lineHeight: "1", letterSpacing: "-0.025em", fontWeight: "750" }],
        page: ["clamp(2rem, 3.6vw, 3rem)", { lineHeight: "1.05", letterSpacing: "-0.02em", fontWeight: "750" }],
        section: ["clamp(1.625rem, 2.6vw, 2.25rem)", { lineHeight: "1.12", letterSpacing: "-0.015em", fontWeight: "700" }],
      },
      maxWidth: { page: "1240px" },
    },
  },
  plugins: [],
};

export default config;
