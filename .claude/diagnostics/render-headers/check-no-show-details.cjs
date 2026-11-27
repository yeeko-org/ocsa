// Compiles every SFC of the front with the project's own @vue/compiler-sfc
// and reports any surviving reader, declaration or binding of a prop
// (default show_details), in any case form, in the *compiled* output — so
// auto-imports, prop destructuring and template shorthands can't hide it.
// Also lists components whose compiled props include it.
//
// Usage: node check-no-show-details.cjs [/path/to/nuxt] [prop_name]

const fs = require('node:fs')
const path = require('node:path')

const ROOT = process.argv[2] || '/home/rick/dev/ibero/ocsa/nuxt'
const PROP = process.argv[3] || 'show_details'
const sfc = require(require.resolve('vue/compiler-sfc', { paths: [ROOT] }))

const camel = PROP.replace(/_(\w)/g, (_, c) => c.toUpperCase())
const kebab = PROP.replace(/_/g, '-')
const forms = [...new Set([PROP, camel, kebab])]
const re = new RegExp(`(?<![\\w$-])(${forms.map(f => f.replace(/-/g,
  '\\-')).join('|')})(?![\\w$-])`, 'g')

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (['node_modules', '.nuxt', '.output'].includes(e.name)) continue
    const p = path.join(dir, e.name)
    if (e.isDirectory()) walk(p, out)
    else if (/\.(vue|js|ts|mjs)$/.test(e.name)) out.push(p)
  }
  return out
}

let compiled = 0
let errors = 0
const hits = []
for (const file of walk(ROOT)) {
  if (file.includes('__tests__') || file.endsWith('.config.js')) continue
  const src = fs.readFileSync(file, 'utf8')
  let code = src
  if (file.endsWith('.vue')) {
    const { descriptor, errors: pe } = sfc.parse(src, { filename: file })
    if (pe.length) { errors++; console.log('PARSE ERROR', file); continue }
    const id = String(compiled)
    let script = ''
    let bindings
    if (descriptor.script || descriptor.scriptSetup) {
      try {
        const s = sfc.compileScript(descriptor, { id, inlineTemplate: true })
        script = s.content
        bindings = s.bindings
      } catch (e) {
        errors++
        console.log('SCRIPT ERROR', file, e.message.split('\n')[0])
        continue
      }
      const declared = Object.keys(bindings || {}).filter(k =>
        bindings[k] === 'props' && forms.includes(k))
      if (declared.length) hits.push([file, 'declared prop', declared])
    }
    let tpl = ''
    if (descriptor.template && !descriptor.scriptSetup) {
      const t = sfc.compileTemplate({ source: descriptor.template.content,
        filename: file, id, compilerOptions: { bindingMetadata: bindings } })
      tpl = t.code
    }
    code = script + '\n' + tpl
    compiled++
  }
  const m = code.match(re)
  if (m) hits.push([file, 'reference in compiled code', [...new Set(m)]])
}

console.log(`compiled SFCs: ${compiled}, compile errors: ${errors}`)
console.log(`forms searched: ${forms.join(', ')}`)
if (!hits.length) console.log('no reader, declaration or binding found')
for (const h of hits) console.log(h[1], '|', path.relative(ROOT, h[0]), '|',
  h[2].join(', '))
