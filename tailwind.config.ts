import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          main: "#020d18",
          card: "#041c2e",
          input: "#021424",
          border: "#082842",
          borderLight: "#0a3452",
          hover: "#092942",
        },
        primary: {
          lime: "#7ac925",
          green: "#74bf22",
          cyan: "#009ce3",
          darkGreen: "#0c4728",
        },
        status: {
          activeBg: "rgba(12, 71, 40, 0.6)",
          activeText: "#2ce67a",
          blockedBg: "rgba(87, 24, 24, 0.6)",
          blockedText: "#ff5252",
          pendingBg: "rgba(92, 72, 18, 0.6)",
          pendingText: "#fadb14",
        },
      },
      fontFamily: {
        sans: ["var(--font-nunito)", "sans-serif"],
      },
      boxShadow: {
        none: "none",
      },
    },
  },
  plugins: [],
};

export default config;
