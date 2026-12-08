// LogicFables: a daily discrete-math puzzle built around the mistakes people really make.
// Built on FablesCore: this file supplies the settings, the puzzle renderer and the checker.

(function () {
  const LETTERS = ['A', 'B', 'C', 'D'];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'onclick') node.addEventListener('click', v);
      else if (k === 'disabled') node.disabled = true;
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) if (c != null && c !== false) node.append(c);
    return node;
  }

  function render(puzzle, area, play) {
    area.append(
      el('p', { class: 'lg-prompt' }, puzzle.prompt),
      el('ul', { class: 'lg-options', 'aria-label': 'Four choices' }, puzzle.choices.map((text, i) => {
        const tried = play.answers.includes(i);
        const reveal = play.done && i === puzzle.answer;
        return el('li', {}, el('button', {
          type: 'button',
          class: ['lg-option', reveal && 'is-answer', tried && !reveal && 'tried'].filter(Boolean).join(' '),
          disabled: play.done || tried,
          'aria-label': `Choice ${LETTERS[i]}: ${text}${reveal ? ', the answer' : tried ? ', already tried' : ''}`,
          onclick: () => play.submit(i),
        }, el('span', { class: 'lg-letter', 'aria-hidden': 'true' }, LETTERS[i]), el('span', { class: 'lg-text' }, text)));
      })));
  }

  Fables.start({
    game: {
      id: 'logicfables',
      name: 'LogicFables',
      tagline: 'Say exactly what you mean',
      icon: 'icons/icon.svg',
      color: '#6b2154',
      colorDark: '#d9a7c7',
      year: 2026,
      maxAttempts: 2,
      url: 'https://collegeville.github.io/LogicFables/',
      feedbackUrl: 'https://github.com/Collegeville/LogicFables/issues/new?title=Puzzle%20{id}%20({serial})', // problem reports, from every puzzle
      version: window.LOGICFABLES_BANK.version, // stamped by the publish; none when opened from disk
      conceptLabels: {
        logic: 'Logic',
        counting: 'Counting',
        sums: 'Sums',
        pigeonhole: 'Pigeonhole',
        sets: 'Sets',
        induction: 'Induction',
        graphs: 'Graphs',
        mixed: 'Mixed',
      },
      help: `
        <h2>How to play</h2>
        <p>Each day brings one question from discrete math, with four choices: a negation, an if-then, a count, a sum, a set or a network. One choice is right. Each of the other three is exactly what a common mistake gives: negating "all" as "none", reading an if-then backwards, counting ordered picks for a group, forgetting an overlap.</p>
        <p>You get two tries. Afterwards you see why the right answer is right, which mistake led to each wrong choice, and a one-line moral. Every answer was worked out twice: once the usual way, and once by a truth table or by listing every case.</p>
        <p>Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root.</p>
        <p>LogicFables is part of the Fables family of games, which keep people sharp at the skills AI now does quickly, so they can still judge its work.</p>`,
      about: `
        <h2>Why these puzzles</h2>
        <p>LogicFables is a daily puzzle for the reasoning behind computer science and mathematics. Each one is built around a mistake that careful people still make, and the wrong choices are exactly what those mistakes produce.</p>
        <h2>Why now</h2>
        <p>Specifications, test conditions, database queries and proofs all hinge on "all", "some", "if" and "not", and AI tools now write them quickly and confidently. Whether a condition says what you meant, or a count is right, is still a judgment you have to make yourself.</p>
        <h2>What you'll learn</h2>
        <ol>
          <li><strong>Negation:</strong> the opposite of "all" is "not all", and the opposite of "some" is "none".</li>
          <li><strong>If-then:</strong> the contrapositive keeps the meaning; the converse doesn't; a false "if" never breaks a promise.</li>
          <li><strong>Counting:</strong> multiply independent choices, and divide out order when choosing a group.</li>
          <li><strong>Overlaps:</strong> for "or", subtract what you counted twice.</li>
          <li><strong>Sums and induction:</strong> closed forms, and why a proof needs both a step and a start.</li>
          <li><strong>Networks:</strong> every edge has two ends, and odd degrees decide whether a walk can use every road once.</li>
        </ol>`,
    },

    bank: window.LOGICFABLES_BANK,
    render,
    check(puzzle, answer) {
      return answer === puzzle.answer ? { correct: true, mark: 'hit' } : { correct: false, mark: 'miss' };
    },
  });
})();
