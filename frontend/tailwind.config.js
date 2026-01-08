/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Dark theme custom colors
        dark: {
          bg: '#0f172a',        // Main background
          surface: '#1e293b',   // Card/surface background
          elevated: '#334155',  // Elevated elements
          border: '#475569',    // Borders
          hover: '#64748b',     // Hover states
        },
        primary: {
          DEFAULT: '#8b5cf6',   // Vibrant purple
          light: '#a78bfa',
          dark: '#7c3aed',
        },
        success: {
          DEFAULT: '#10b981',   // Bright green
          light: '#34d399',
          dark: '#059669',
        },
        danger: {
          DEFAULT: '#ef4444',   // Vibrant red
          light: '#f87171',
          dark: '#dc2626',
        },
        warning: {
          DEFAULT: '#f59e0b',   // Amber
          light: '#fbbf24',
          dark: '#d97706',
        },
        info: {
          DEFAULT: '#3b82f6',   // Blue
          light: '#60a5fa',
          dark: '#2563eb',
        },
      },
      boxShadow: {
        'dark': '0 4px 6px -1px rgba(0, 0, 0, 0.3), 0 2px 4px -1px rgba(0, 0, 0, 0.2)',
        'dark-lg': '0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -2px rgba(0, 0, 0, 0.2)',
        'dark-xl': '0 20px 25px -5px rgba(0, 0, 0, 0.3), 0 10px 10px -5px rgba(0, 0, 0, 0.2)',
      },
    },
  },
  plugins: [],
}


