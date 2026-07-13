import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Terminal dark surfaces (no pure black)
        base: '#0d1117',
        panel: '#161b26',
        'panel-alt': '#1a1a2e',
        elevated: '#1f2633',
        border: '#2a3140',
        'border-muted': '#232a37',
        // Text
        'text-primary': '#e6edf3',
        'text-muted': '#8b949e',
        'text-dim': '#5c6773',
        // Brand
        accent: '#ecad0a', // yellow
        primary: '#209dd7', // blue
        secondary: '#753991', // purple (submit buttons)
        // P&L / ticks
        up: '#26a269',
        down: '#e5484d',
        'up-flash': 'rgba(38, 162, 105, 0.35)',
        'down-flash': 'rgba(229, 72, 77, 0.35)',
      },
      fontFamily: {
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      keyframes: {
        'flash-up': {
          '0%': { backgroundColor: 'rgba(38, 162, 105, 0.45)' },
          '100%': { backgroundColor: 'transparent' },
        },
        'flash-down': {
          '0%': { backgroundColor: 'rgba(229, 72, 77, 0.45)' },
          '100%': { backgroundColor: 'transparent' },
        },
      },
      animation: {
        'flash-up': 'flash-up 500ms ease-out',
        'flash-down': 'flash-down 500ms ease-out',
      },
    },
  },
  plugins: [],
};

export default config;
