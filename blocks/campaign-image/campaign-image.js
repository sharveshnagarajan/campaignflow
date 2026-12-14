export default function decorate(block) {
  block.querySelectorAll('img').forEach((image) => {
    image.loading = 'lazy';
    image.decoding = 'async';
    if (!image.hasAttribute('alt')) image.dataset.needsAlt = 'true';
    else delete image.dataset.needsAlt;
  });
}
