import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        civic: {
          bg: "#F6F5F0",
          surface: "#FFFFFF",
          subtle: "#EFECE4",
          text: "#202A27",
          muted: "#727873",
          brand: "#53665A",
          brandHover: "#435349",
          accent: "#D9A441",
          border: "#E5E5DF",
          success: "#477B5C",
          warning: "#C28A32",
          danger: "#B94B43",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        display: ["Manrope", "Inter", "sans-serif"],
      },
      borderRadius: {
        sm: "4px",
        DEFAULT: "6px",
        md: "6px",
        lg: "8px",
      },
    },
  },
  plugins: [],
} satisfies Config;
