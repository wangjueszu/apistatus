/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'status-ok': '#22c55e',
        'status-degraded': '#f59e0b',
        'status-incident': '#ef4444',
        'status-unknown': '#6b7280',
      },
    },
  },
  plugins: [],
}