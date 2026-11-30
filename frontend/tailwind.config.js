/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#0F172A',
        surface: '#1E293B',
        accent: '#0891B2',
        cyanGlow: '#22D3EE',
      },
    },
  },
  plugins: [],
};
