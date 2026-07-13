import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        // Terminal dark surfaces (no pure black) — a proper elevation ladder.
        base: '#0a0e16', // app backdrop (deepest)
        'base-alt': '#0d1117', // secondary backdrop for gradients
        panel: '#141a24', // resting panel surface
        'panel-alt': '#1a1a2e', // brand-tinted panel (header/chat)
        'panel-glass': 'rgba(20, 26, 36, 0.72)', // frosted surfaces
        elevated: '#1f2633', // hovered rows / raised chips
        'elevated-hi': '#252d3d', // top of the stack
        border: '#2a3140',
        'border-muted': '#212836',
        'border-hi': '#3a4356', // hairline highlight on hover
        // Text
        'text-primary': '#e6edf3',
        'text-muted': '#8b949e',
        'text-dim': '#5c6773',
        // Brand (unchanged per PLAN.md §2)
        accent: '#ecad0a', // yellow
        'accent-soft': '#f5c542',
        primary: '#209dd7', // blue
        'primary-soft': '#4fbdf0',
        secondary: '#753991', // purple (submit buttons)
        'secondary-soft': '#9b52bd',
        // P&L / ticks
        up: '#26a269',
        'up-soft': '#3ecf8e',
        down: '#e5484d',
        'down-soft': '#ff6b70',
        'up-flash': 'rgba(38, 162, 105, 0.35)',
        'down-flash': 'rgba(229, 72, 77, 0.35)',
      },
      fontFamily: {
        mono: [
          'var(--font-mono)',
          'ui-monospace',
          'SFMono-Regular',
          'Menlo',
          'Consolas',
          'monospace',
        ],
        sans: [
          'var(--font-sans)',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'Segoe UI',
          'Roboto',
          'sans-serif',
        ],
      },
      fontSize: {
        '2xs': ['0.6875rem', { lineHeight: '0.875rem' }],
      },
      boxShadow: {
        // Layered elevation for panels and floating surfaces.
        panel:
          '0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.7)',
        'panel-hover':
          '0 1px 0 0 rgba(255,255,255,0.05) inset, 0 12px 32px -12px rgba(0,0,0,0.8)',
        float: '0 16px 48px -16px rgba(0,0,0,0.85)',
        'glow-primary': '0 0 0 1px rgba(32,157,215,0.35), 0 0 18px -4px rgba(32,157,215,0.55)',
        'glow-accent': '0 0 0 1px rgba(236,173,10,0.35), 0 0 18px -4px rgba(236,173,10,0.5)',
        'glow-up': '0 0 12px -2px rgba(38,162,105,0.6)',
        'glow-down': '0 0 12px -2px rgba(229,72,77,0.6)',
        'inner-hi': 'inset 0 1px 0 0 rgba(255,255,255,0.04)',
      },
      backgroundImage: {
        'brand-gradient':
          'linear-gradient(90deg, #ecad0a 0%, #209dd7 50%, #753991 100%)',
        'accent-gradient': 'linear-gradient(90deg, #ecad0a 0%, #f5c542 100%)',
        'app-radial':
          'radial-gradient(1200px 600px at 15% -10%, rgba(32,157,215,0.10), transparent 60%), radial-gradient(1000px 500px at 100% 0%, rgba(117,57,145,0.12), transparent 55%)',
        'panel-sheen':
          'linear-gradient(180deg, rgba(255,255,255,0.035) 0%, rgba(255,255,255,0) 40%)',
        shimmer:
          'linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.06) 50%, rgba(255,255,255,0) 100%)',
      },
      keyframes: {
        // Kept exactly (PriceCell + tests depend on these names).
        'flash-up': {
          '0%': { backgroundColor: 'rgba(38, 162, 105, 0.45)' },
          '100%': { backgroundColor: 'transparent' },
        },
        'flash-down': {
          '0%': { backgroundColor: 'rgba(229, 72, 77, 0.45)' },
          '100%': { backgroundColor: 'transparent' },
        },
        'pulse-ring': {
          '0%': { boxShadow: '0 0 0 0 rgba(38,162,105,0.55)' },
          '70%': { boxShadow: '0 0 0 6px rgba(38,162,105,0)' },
          '100%': { boxShadow: '0 0 0 0 rgba(38,162,105,0)' },
        },
        shimmer: {
          '100%': { transform: 'translateX(100%)' },
        },
        'msg-in': {
          '0%': { opacity: '0', transform: 'translateY(6px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
      },
      animation: {
        'flash-up': 'flash-up 500ms ease-out',
        'flash-down': 'flash-down 500ms ease-out',
        'pulse-ring': 'pulse-ring 2s ease-out infinite',
        shimmer: 'shimmer 1.6s ease-in-out infinite',
        'msg-in': 'msg-in 240ms cubic-bezier(0.22,1,0.36,1)',
        'fade-in': 'fade-in 300ms ease-out',
      },
    },
  },
  plugins: [],
};

export default config;
