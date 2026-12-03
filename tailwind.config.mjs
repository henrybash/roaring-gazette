import typography from '@tailwindcss/typography';
import defaultTheme from 'tailwindcss/defaultTheme';

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{astro,html,js,jsx,md,mdx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#0f1b33',
        paper: '#f5f8fd',
        // Accent blue ("roar" is the site's accent scale)
        roar: {
          50: '#eef5ff', 100: '#dbe9ff', 200: '#bfd8ff', 300: '#93bdfd', 400: '#5f99f8',
          500: '#3577ef', 600: '#1f5bd6', 700: '#1a48ad', 800: '#1b3f8a', 900: '#1b366d',
        },
        navy: { 600: '#1e3a6e', 700: '#17305c', 800: '#11254a', 900: '#0b1a36' },
      },
      fontFamily: {
        serif: ['"Source Serif 4"', 'Georgia', ...defaultTheme.fontFamily.serif],
        display: ['"Playfair Display"', 'Georgia', ...defaultTheme.fontFamily.serif],
        sans: ['Inter', ...defaultTheme.fontFamily.sans],
      },
    },
  },
  plugins: [typography],
};
