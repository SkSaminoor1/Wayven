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
        border: "hsl(var(--border, 120 12% 88%))",
        input: "hsl(var(--input, 120 12% 88%))",
        ring: "hsl(var(--ring, 162 65% 25%))",
        background: "hsl(var(--background, 45 25% 97%))",
        foreground: "hsl(var(--foreground, 137 13% 15%))",
        primary: {
          DEFAULT: "hsl(var(--primary, 162 65% 25%))", // Forest Green #176B52
          foreground: "hsl(var(--primary-foreground, 0 0% 100%))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary, 128 20% 93%))", // Soft Sage #E7F0E8
          foreground: "hsl(var(--secondary-foreground, 175 62% 19%))", // Dark Teal #124E4A
        },
        accent: {
          DEFAULT: "hsl(var(--accent, 162 65% 25%))", // Forest Green #176B52
          foreground: "hsl(var(--accent-foreground, 0 0% 100%))",
        },
        brand: {
          primary: "#176B52",
          deep: "#104B3F",
          teal: "#124E4A",
          sage: "#E7F0E8",
          surface: "#F4F8F3",
          bg: "#FAFAF6",
          text: "#202923",
          muted: "#66736A",
          border: "#DCE5DC",
          gold: "#E8C56A",
        },
      },
      borderRadius: {
        lg: "0.5rem",
        md: "calc(0.5rem - 2px)",
        sm: "calc(0.5rem - 4px)",
      },
    },
  },
  plugins: [],
};

export default config;
