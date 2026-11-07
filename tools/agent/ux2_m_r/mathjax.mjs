// The offline build binds the SVG outline assets to a fixed map.
import {mathjax} from '@mathjax/src/js/mathjax.js';
import {TeX} from '@mathjax/src/js/input/tex.js';
import {SVG} from '@mathjax/src/js/output/svg.js';
import {liteAdaptor} from '@mathjax/src/js/adaptors/liteAdaptor.js';
import {RegisterHTMLHandler} from '@mathjax/src/js/handlers/html.js';
import '@mathjax/src/js/input/tex/ams/AmsConfiguration.js';
import '@mathjax/src/js/input/tex/boldsymbol/BoldsymbolConfiguration.js';
import {loadFontChunk} from 'ux2mr:svg-fonts';

mathjax.asyncIsSynchronous = true;
mathjax.asyncLoad = loadFontChunk;
const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const input = new TeX({
  packages: ['base', 'ams', 'boldsymbol'],
  tags: 'none',
  maxBuffer: 4096,
  maxMacros: 256,
  maxTemplateSubtitutions: 256, // Spelling in MathJax 4.1.3 source.
  formatError(_jax, error) { throw error; },
});
const output = new SVG({
  fontCache: 'none',
  mtextInheritFont: false,
  linebreaks: {inline: false},
});
const document = mathjax.document('', {InputJax: input, OutputJax: output});

globalThis.ux2mrVersion = mathjax.version;
const resourceErrors = new Set(['MaxBufferSize', 'MaxMacroSub1', 'MaxMacroSub2', 'MaxTemplateSubs']);
globalThis.ux2mrLayout = (tex, display) => {
  input.reset();
  let wrapper;
  try {
    wrapper = document.convert(tex, {display, em: 16, ex: 8, containerWidth: 2048});
  } catch (error) {
    if (resourceErrors.has(error.id)) return null;
    throw error;
  }
  const children = adaptor.childNodes(wrapper);
  if (children.length !== 1 || adaptor.kind(children[0]) !== 'svg') {
    throw new Error('Expected one self-contained SVG');
  }
  const markup = adaptor.serializeXML(children[0]);
  return markup.length <= 256 * 1024 ? markup : null;
};
