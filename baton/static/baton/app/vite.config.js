import { copyFileSync, mkdirSync, readFileSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'

const here = dirname(fileURLToPath(import.meta.url))
// the Python package (baton/), three levels up from baton/static/baton/app
const packageDir = resolve(here, '../../..')

// The Lucide sprite ships inside the Python package, not among the static
// files: the {% baton_icon %} template tag inlines the symbols it needs, so
// browsers never download the whole set.
function vendorIcons () {
  const files = [
    ['node_modules/lucide-static/sprite.svg', 'icons/lucide.svg'],
    ['node_modules/lucide-static/LICENSE', 'icons/LICENSE.lucide'],
  ]
  return {
    name: 'baton-vendor-icons',
    buildStart () {
      for (const [from, to] of files) {
        const src = resolve(here, from)
        const dest = resolve(packageDir, to)
        if (existsSync(dest) && readFileSync(dest).equals(readFileSync(src))) continue
        mkdirSync(dirname(dest), { recursive: true })
        copyFileSync(src, dest)
      }
    },
  }
}

export default defineConfig(({ mode }) => ({
  // asset urls in baton.css stay relative to it, whatever the STATIC_URL
  base: './',
  publicDir: false,
  plugins: [tailwindcss(), vendorIcons()],
  define: {
    BATON_REVISION: JSON.stringify(process.env.BATON_REVISION || 'dev'),
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    target: 'es2022',
    // one baton.css, linked by the template, instead of styles injected by JS
    // (no flash of unstyled content, no CSP nonce needed for them)
    cssCodeSplit: false,
    sourcemap: mode === 'development',
    minify: mode !== 'development',
    rolldownOptions: {
      input: resolve(here, 'src/main.js'),
      output: {
        // a classic script, loaded synchronously in the <head>: the inline
        // scripts of a project can then use window.Baton right after it
        format: 'iife',
        entryFileNames: 'baton.js',
        assetFileNames: (asset) =>
          (asset.names || []).some((name) => name.endsWith('.css'))
            ? 'baton.css'
            : 'assets/[name]-[hash][extname]',
      },
    },
  },
}))
