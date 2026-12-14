export default function decorate(block) {
  const title = block.querySelector('h2, h3')?.textContent.trim();
  if (title) {
    block.setAttribute('role', 'region');
    block.setAttribute('aria-label', title);
  }
}
