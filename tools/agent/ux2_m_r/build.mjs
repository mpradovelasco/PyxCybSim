// Experimental build only. Node and npm are not needed to run the Qt worker.
import {readFile, readdir, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';

const work = resolve(process.argv[2]);
const require = createRequire(join(work, 'package.json'));
const esbuild = require('esbuild');
const fontPrefix = '@mathjax/mathjax-newcm-font';
const fontRoot = join(work, 'node_modules', fontPrefix, 'mjs', 'svg', 'dynamic');
const fontFiles = (await readdir(fontRoot)).filter(name => /^[a-z0-9-]+\.js$/.test(name)).sort();
if (!fontFiles.includes('latin.js')) throw new Error('Missing pinned SVG font chunks');

const fonts = {
  name: 'pinned-svg-fonts',
  setup(build) {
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

for (const name of ['mathjax', 'katex']) {
  const contents = await readFile(new URL('./' + name + '.mjs', import.meta.url), 'utf8');
  const result = await esbuild.build({
    stdin: {contents, resolveDir: work, sourcefile: name + '.mjs', loader: 'js'},
    outfile: join(work, name + '.bundle.js'),
    bundle: true,
    format: 'iife',
    platform: 'neutral',
    target: 'es2016',
    banner: {js: [
      "if (typeof globalThis === 'undefined') this.globalThis = this;",
      "if (!Object.hasOwn) Object.defineProperty(Object, 'hasOwn', {value: (object, key) => Object.prototype.hasOwnProperty.call(object, key)});",
    ].join('\n')},
    minify: !process.argv.includes("--debug"),
    legalComments: 'inline',
    metafile: true,
    plugins: name === 'mathjax' ? [fonts] : [],
  });
  if (Object.values(result.metafile.outputs).some(output => output.imports.length)) {
    throw new Error('Prototype bundles must have no runtime imports');
  }
  await writeFile(join(work, name + '.metafile.json'), JSON.stringify(result.metafile, null, 2));
  console.log(JSON.stringify({backend: name, outputs: result.metafile.outputs,
    svgFontChunks: name === 'mathjax' ? fontFiles.length : 0}, (key, value) => key === 'inputs' ? undefined : value));
}
