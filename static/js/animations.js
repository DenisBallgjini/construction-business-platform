'use strict';
const menu = document.querySelector('.menu');
menu.addEventListener('click', () => {
  menu.setAttribute('aria-expanded', String(menu.getAttribute('aria-expanded') !== 'true'));
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    menu.setAttribute('aria-expanded', 'false');
    menu.focus();
  }
});
const quote = document.querySelector('#quote');
if (quote && !quote.querySelector('[role=alert]')) {
  const [first, second] = quote.querySelectorAll('fieldset');
  const next = quote.querySelector('#next');
  const back = quote.querySelector('#back');
  next.hidden = back.hidden = false;
  second.hidden = true;
  function showStep(step) {
    first.hidden = step !== first;
    second.hidden = step !== second;
    step.querySelector('input,select').focus();
  }
  next.onclick = () => {
    if (Array.from(first.elements).every(field => field.reportValidity())) showStep(second);
  };
  back.onclick = () => showStep(first);
  quote.addEventListener('keydown', event => {
    if (!first.hidden && event.key === 'Enter' && event.target.tagName === 'INPUT') {
      event.preventDefault();
      next.click();
    }
  });
}
const dialog = document.querySelector('dialog');
if (dialog && dialog.showModal) {
  const links = Array.from(document.querySelectorAll('.gallery a'));
  let current = 0;
  function show(index) {
    current = (index + links.length) % links.length;
    const image = dialog.querySelector('img');
    image.src = links[current].href;
    image.alt = links[current].querySelector('img').alt;
  }
  links.forEach((link, index) => link.onclick = event => {
    event.preventDefault();
    show(index);
    dialog.showModal();
  });
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  dialog.querySelectorAll('[data-shift]').forEach(button => {
    button.onclick = () => show(current + Number(button.dataset.shift));
  });
  dialog.onkeydown = event => {
    if (event.key === 'ArrowRight') show(current + 1);
    if (event.key === 'ArrowLeft') show(current - 1);
  };
}
document.documentElement.classList.add('interactive');
