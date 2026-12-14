export default function decorate(block) {
  const heading = block.querySelector('h1, h2');
  if (heading) block.setAttribute('aria-label', heading.textContent.trim());
  block.querySelectorAll('a').forEach((link) => link.classList.add('campaign-cta'));
}
