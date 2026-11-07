// Compare a bare JavaScript host using the same prebuilt MathJax asset.
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {createContext, Script} from 'node:vm';

const start = performance.now();
const context = createContext(Object.create(null), {codeGeneration: {strings: false, wasm: false}});
new Script(readFileSync(process.argv[2], 'utf8')).runInContext(context, {timeout: 3000});
const boot = performance.now() - start;
const loadedRss = process.memoryUsage().rss;
const probe = new Script('ux2mrLayout("\\\\left(\\\\begin{pmatrix}1\\\\\\\\2\\\\end{pmatrix}\\\\right)_{\\\\text{absorción}}", true)');
const layout = probe.runInContext(context, {timeout: 1000});
if (!layout.startsWith('<svg')) {
  throw new Error('Unexpected MathJax SVG shape');
}
console.log(JSON.stringify({boot_ms: boot, host_loaded_rss: loadedRss, node: process.version,
  host: new Script('[typeof fetch, typeof require, typeof process]').runInContext(context),
  output_chars: layout.length, layout_ms: performance.now() - start - boot}));
console.log(layout);
