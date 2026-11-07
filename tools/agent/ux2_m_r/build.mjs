// Build-time only. --product emits the locked, offline STIX Two SVG asset.
import {createHash} from 'node:crypto';
import {readFile, readdir, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';
import {gzipSync} from 'node:zlib';

const work = resolve(process.argv[2]);
const require = createRequire(join(work, 'package.json'));
const esbuild = require('esbuild');
const product = process.argv.includes('--product');
const fontPrefix = product ? '@mathjax/mathjax-stix2-font' : '@mathjax/mathjax-newcm-font';
const fontRoot = join(work, 'node_modules', fontPrefix, 'mjs', 'svg', 'dynamic');
const fontFiles = (await readdir(fontRoot)).filter(name => /^[a-z0-9-]+\.js$/.test(name)).sort();
if (!fontFiles.length) throw new Error('Missing pinned SVG font chunks');

const fonts = {
  name: 'pinned-svg-fonts',
  setup(build) {
    if (product) {
      build.onResolve({filter: /^#default-font\/svg\/default\.js$/}, () => ({
        path: join(work, 'node_modules', fontPrefix, 'mjs/svg/default.js'),
      }));
    }
    build.onResolve({filter: /^ux2mr:svg-fonts$/}, args => ({path: args.path, namespace: 'ux2mr'}));
    build.onLoad({filter: /.*/, namespace: 'ux2mr'}, () => {
      // Static require targets become lazy in-bundle initializers. No host
      // loader is available to text received by the installed JS engine.
      const loaders = fontFiles.map(name => {
        const key = fontPrefix + '/js/svg/dynamic/' + name;
        return JSON.stringify(key) + ': () => require(' + JSON.stringify(fontPrefix + '/mjs/svg/dynamic/' + name) + ')';
      });
      return {
        resolveDir: work,
        contents: 'const fonts = Object.assign(Object.create(null), {' + loaders.join(',') + '});' +
          'export function loadFontChunk(name) { if (!fonts[name]) throw new Error("Unknown bundled font chunk"); return fonts[name](); }',
      };
    });
  },
};

const sha256 = data => createHash('sha256').update(data).digest('hex');
for (const name of product ? ['mathjax'] : ['mathjax', 'katex']) {
  const contents = await readFile(new URL('./' + name + '.mjs', import.meta.url), 'utf8');
  const bundle = product ? 'mathjax.product.js' : name + '.bundle.js';
  const result = await esbuild.build({
    stdin: {contents, resolveDir: work, sourcefile: name + '.mjs', loader: 'js'},
    outfile: join(work, bundle),
    bundle: true,
    format: 'iife',
    platform: 'neutral',
    target: 'es2016',
    banner: {js: [
      ...(product ? ['/*! PyxCybSim offline adaptation of MathJax 4.1.3 with MathJax STIX Two outlines. See adjacent notices. */'] : []),
      "if (typeof globalThis === 'undefined') this.globalThis = this;",
      "if (!Object.hasOwn) Object.defineProperty(Object, 'hasOwn', {value: (object, key) => Object.prototype.hasOwnProperty.call(object, key)});",
    ].join('\n')},
    minify: !process.argv.includes("--debug"),
    legalComments: 'inline',
    metafile: true,
    plugins: name === 'mathjax' ? [fonts] : [],
  });
  if (Object.values(result.metafile.outputs).some(output => output.imports.length)) {
    throw new Error('Offline bundles must have no runtime imports');
  }
  if (product) {
    const inputs = Object.keys(result.metafile.inputs).map(path => path.replaceAll('\\', '/'));
    const packages = [...new Set(inputs.filter(path => path.includes('node_modules/')).map(path =>
      path.slice(path.lastIndexOf('node_modules/') + 13).match(/^(@[^/]+\/[^/]+|[^/]+)/)[0]))].sort();
    if (packages.join(',') !== [fontPrefix, '@mathjax/src'].sort().join(',')) {
      throw new Error('Unexpected runtime bundle inputs: ' + packages.join(', '));
    }
    const lock = JSON.parse(await readFile(join(work, 'package-lock.json'), 'utf8'));
    const raw = await readFile(join(work, bundle));
    const compressed = gzipSync(raw, {level: 9});
    const manifest = {
      bundle: {bytes: raw.length, sha256: sha256(raw), gzip_bytes: compressed.length,
        gzip_sha256: sha256(compressed)},
      components: Object.fromEntries(packages.map(name => [name, lock.packages['node_modules/' + name]])),
      font_modules: inputs.filter(path => path.includes('node_modules/' + fontPrefix + '/'))
        .map(path => path.split('node_modules/' + fontPrefix + '/')[1]).sort(),
      font_chunks: fontFiles.length,
      build: {node: process.version, esbuild: esbuild.version},
    };
    await writeFile(join(work, 'mathjax-svg.js.gz'), compressed);
    await writeFile(join(work, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
    console.log(JSON.stringify(manifest.bundle));
  }
  await writeFile(join(work, name + '.metafile.json'), JSON.stringify(result.metafile, null, 2));
  console.log(JSON.stringify({backend: name, outputs: result.metafile.outputs,
    svgFontChunks: name === 'mathjax' ? fontFiles.length : 0}, (key, value) => key === 'inputs' ? undefined : value));
}
