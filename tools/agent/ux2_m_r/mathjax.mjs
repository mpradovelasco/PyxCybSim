// The offline build binds the SVG outline assets to a fixed map.
import {mathjax} from '@mathjax/src/js/mathjax.js';
import {TeX} from '@mathjax/src/js/input/tex.js';
import {SVG} from '@mathjax/src/js/output/svg.js';
import {liteAdaptor} from '@mathjax/src/js/adaptors/liteAdaptor.js';
import {RegisterHTMLHandler} from '@mathjax/src/js/handlers/html.js';
import {MapHandler} from '@mathjax/src/js/input/tex/MapHandler.js';
import {Macro} from '@mathjax/src/js/input/tex/Token.js';
import TexError from '@mathjax/src/js/input/tex/TexError.js';
import '@mathjax/src/js/input/tex/ams/AmsConfiguration.js';
import '@mathjax/src/js/input/tex/boldsymbol/BoldsymbolConfiguration.js';
import {loadFontChunk} from 'ux2mr:svg-fonts';

const maxBuffer = 4096;
const maxColumnRepeats = 256;
const maxAlignedColumns = 256;

mathjax.asyncIsSynchronous = true;
mathjax.asyncLoad = loadFontChunk;
const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const input = new TeX({
  packages: ['base', 'ams', 'boldsymbol'],
  tags: 'none',
  maxBuffer,
  maxMacros: 256,
  maxTemplateSubtitutions: 256, // Spelling in MathJax 4.1.3 source.
  formatError(_jax, error) { throw error; },
});

const columnParser = input.parseOptions.columnParser;
// MathJax 4.1.3 expands *{n}{...} before checking the resulting template.
columnParser.repeat = function (state) {
  const countText = this.getBraces(state);
  const columns = this.getBraces(state);
  if (!/^(?:0|[1-9][0-9]*)$/.test(countText)) {
    throw new TexError('ColArgNotNum', 'First argument to %1 column specifier must be a number', '*');
  }
  const count = Number(countText);
  const suffixLength = state.template.length - state.i;
  if (count > maxColumnRepeats || count * columns.length + suffixLength > maxBuffer) {
    throw new TexError('MaxColumns', 'Array column template exceeds the layout budget');
  }
  state.template = columns.repeat(count) + state.template.slice(state.i);
  state.i = 0;
};
// Column definitions are disabled. input.reset() leaves this table intact.
Object.freeze(columnParser.columnHandler);

// AlignAt builds a template and XalignAt pads rows from the supplied pair count.
// Use MathJax's argument readers, then let the original handlers parse normally.
const environments = MapHandler.getMap('AMSmath-environment');
for (const name of ['alignat', 'alignat*', 'alignedat', 'xalignat', 'xalignat*', 'xxalignat']) {
  const {token, func, args} = environments.lookup(name);
  environments.add(name, new Macro(token, (parser, begin, ...options) => {
    const start = parser.i;
    const command = '\\begin{' + name + '}';
    if (name === 'alignedat') parser.GetBrackets(command);
    const count = parser.GetArgument(command);
    if (!/[^0-9]/.test(count) && 2 * Number(count) > maxAlignedColumns) {
      throw new TexError('MaxColumns', 'Alignment column count exceeds the layout budget');
    }
    parser.i = start;
    return func(parser, begin, ...options);
  }, args));
}

const output = new SVG({
  fontCache: 'none',
  mtextInheritFont: false,
  linebreaks: {inline: false},
});
const document = mathjax.document('', {InputJax: input, OutputJax: output});

globalThis.ux2mrVersion = mathjax.version;
const resourceErrors = new Set(['MaxBufferSize', 'MaxMacroSub1', 'MaxMacroSub2', 'MaxTemplateSubs', 'MaxColumns']);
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
