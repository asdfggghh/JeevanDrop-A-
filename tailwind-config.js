tailwind.config = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        blood: { 
          50: '#fff1f1', 
          100: '#ffe0e0', 
          300: '#ff9999', 
          400: '#ff6b6b',
          500: '#e63946', 
          600: '#c0392b', 
          700: '#922b21', 
          900: '#4a0a0a' 
        },
        dark: {
          900: '#060606',
          800: '#0a0a0a',
          700: '#151515'
        }
      },
      fontFamily: { 
        inter: ['Inter', 'sans-serif'] 
      },
      animation: { 
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite', 
        'float': 'float 6s ease-in-out infinite', 
        'float-slow': 'float-slow 8s ease-in-out infinite',
        'count-up': 'countup 2s ease-out forwards',
        'fade-in': 'fadeIn 0.6s ease-out forwards',
        'slide-up': 'slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards'
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' }
        },
        slideUp: {
          '0%': { transform: 'translateY(20px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' }
        }
      }
    }
  }
}
