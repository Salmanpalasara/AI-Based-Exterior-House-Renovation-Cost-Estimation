/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f5fa',
          100: '#e1ebf5',
          500: '#2d5a8a',
          600: '#1e3a5f',
          700: '#172d4a',
          800: '#112238',
        },
        terracotta: {
          50: '#fdf5f0',
          100: '#fae6d8',
          500: '#c26d3a',
          600: '#a85a2d',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
