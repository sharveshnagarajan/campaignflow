export default function decorate(block) {
  block.setAttribute('role', 'region');
  const heading = block.querySelector('h2');
  if (heading) block.setAttribute('aria-label', heading.textContent);
}
