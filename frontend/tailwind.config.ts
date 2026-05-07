import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  "#EEF3FA",
          100: "#D6E4F7",
          600: "#2A4F8C",
          700: "#1B3A6B",
          800: "#1B2A4A",
          900: "#0F1E38",
        },
        success: {
          50:  "#E8F6EE",
          100: "#D1EFE1",
          600: "#1A7A55",
          700: "#1A6640",
          800: "#0D4A2A",
        },
        warning: {
          50:  "#FFF4E0",
          100: "#FDDCAA",
          600: "#B86B00",
          700: "#9A5500",
          800: "#7A3F00",
        },
        danger: {
          50:  "#FEF2F2",
          100: "#FDDEDE",
          700: "#8C1A1A",
          800: "#7A1515",
        },
        override: {
          bg:     "#F5F0FF",
          border: "#C4B5FD",
          text:   "#5B21B6",
        },
        surface: "#FFFFFF",
        subtle:  "#F8F9FB",
        page:    "#F5F7FA",
        hover:   "#F3F5F8",
      },
      borderColor: {
        DEFAULT: "#EEF1F5",
        strong:  "#DDE2EA",
      },
      borderWidth: {
        DEFAULT: "0.5px",
      },
      fontFamily: {
        sans: ["Inter", "SF Pro Display", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      fontSize: {
        display: ["32px", { lineHeight: "1.1", fontWeight: "700" }],
        h1:      ["22px", { lineHeight: "1.2", fontWeight: "700" }],
        h2:      ["16px", { lineHeight: "1.3", fontWeight: "600" }],
        h3:      ["13px", { lineHeight: "1.4", fontWeight: "600" }],
        body:    ["14px", { lineHeight: "1.6", fontWeight: "400" }],
        small:   ["12px", { lineHeight: "1.5", fontWeight: "400" }],
        micro:   ["11px", { lineHeight: "1",   fontWeight: "500" }],
      },
      spacing: {
        "1":  "4px",
        "2":  "8px",
        "3":  "12px",
        "4":  "16px",
        "5":  "20px",
        "6":  "24px",
        "8":  "32px",
        "10": "40px",
        "12": "48px",
        "16": "64px",
      },
      borderRadius: {
        sm:   "4px",
        md:   "6px",
        lg:   "10px",
        xl:   "14px",
        full: "9999px",
      },
      boxShadow: {
        none: "none",
      },
      maxWidth: {
        content: "1280px",
      },
    },
  },
  plugins: [],
};

export default config;
