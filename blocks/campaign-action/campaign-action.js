export default function decorate(block) {
  block.querySelectorAll('a').forEach((link) => {
    if (link.protocol === 'https:') link.rel = 'noopener noreferrer';
    else link.removeAttribute('href');
  });
}
