/** @type {import('tailwindcss').Config} */
const rgbToken = (token) => `rgb(var(--ts-${token}-rgb) / <alpha-value>)`;

module.exports = {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          navy: "var(--ts-brand-navy)",
          gold: "var(--ts-antique-gold)",
        },
        canvas: rgbToken("background"),
        surface: {
          DEFAULT: rgbToken("surface"),
          elevated: rgbToken("surface-elevated"),
        },
        text: {
          primary: rgbToken("text"),
          secondary: rgbToken("text-secondary"),
          muted: rgbToken("text-muted"),
        },
        border: rgbToken("border"),
        focus: "var(--ts-focus)",
        success: "var(--ts-success-text)",
        warning: "var(--ts-warning-text)",
        error: "var(--ts-error-text)",
      },
      borderRadius: {
        control: "var(--ts-radius-control)",
        panel: "var(--ts-radius-panel)",
      },
      boxShadow: {
        panel: "var(--ts-shadow-panel)",
      },
      fontFamily: {
        heading: "var(--ts-font-heading)",
        body: "var(--ts-font-body)",
        editor: "var(--ts-font-editor)",
      },
    },
  },
  plugins: [],
};
