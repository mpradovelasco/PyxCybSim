// Experimental comparator. Returns native KaTeX markup for inspection only.
import katex from 'katex';

globalThis.ux2mrVersion = katex.version;
globalThis.ux2mrLayout = (tex, display) => {
  const markup = katex.renderToString(tex, {
    displayMode: display,
    throwOnError: true,
    strict: 'error',
    trust() { throw new Error('Resource or HTML command is disabled'); },
    maxExpand: 256,
    maxSize: Infinity, // This comparator never projects its HTML.
    macros: {},
    globalGroup: false,
    output: 'htmlAndMathml',
  });
  return markup.length <= 256 * 1024 ? markup : null;
};
