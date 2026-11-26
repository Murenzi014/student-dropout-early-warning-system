module.exports = {
  content: ['./templates/**/*.html', './static/js/**/*.js'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff6ff',
          500: '#3b82f6',
          600: '#2563eb',
          900: '#0f172a'
        }
      },
      boxShadow: {
        soft: '0 8px 25px rgba(15, 23, 42, 0.08)'
      }
    }
  },
  plugins: []
};
