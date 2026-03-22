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
        // Priority colors matching Phase I
        priority: {
          high: "#ef4444",    // red-500
          medium: "#eab308",  // yellow-500
          low: "#22c55e",     // green-500
        },
        overdue: "#dc2626",   // red-600
      },
    },
  },
  plugins: [],
};

export default config;
