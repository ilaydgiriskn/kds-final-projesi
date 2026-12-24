/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: { 50: '#eef2fa', 100: '#d9e1f2', 200: '#b3c3e3', 500: '#2f4f93', 600: '#1f3a78', 700: '#172d5e', 800: '#102148', 900: '#0b1736' },
      },
    },
  },
  plugins: [],
}
