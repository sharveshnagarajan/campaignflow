export default function decorate(block) {
  block.querySelectorAll('img').forEach((image) => {
    image.loading = 'lazy';
  });
}
