export default function decorate(block) {
  block.querySelectorAll('a[href]').forEach((link) => {
    if (link.protocol === 'https:' && !link.username && !link.password && link.textContent.trim()) {
      link.rel = 'noopener noreferrer';
    } else {
      link.removeAttribute('href');
    }
  });
}
