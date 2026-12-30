import type { Config } from "tailwindcss";

// Trail-sign palette: black on orange, with white for reading. Severity
// colours appear only on severity marks, always next to a word or a count, and
// stay away from the orange of the brand.
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        sign: { DEFAULT: "#ff9440", deep: "#f07f26" },
        ink: { DEFAULT: "#1a1310", soft: "#5f5650" },
        rule: "#dad4cf",
        sev: {
          critical: "#7d0a2c",
          high: "#d6284b",
          medium: "#b98a1d",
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
