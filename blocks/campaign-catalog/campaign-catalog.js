export default function decorate(block) {
  const rows = [...block.children];
  const cards = rows.map((row) => {
    const brand = row.children[0]?.textContent.trim() || 'Other';
    const article = document.createElement('article');
    article.dataset.brand = brand;
    article.append(...row.children);
    return article;
  });
  const label = document.createElement('label');
  label.textContent = 'Filter by brand ';
  const select = document.createElement('select');
  const brands = ['All brands', ...new Set(cards.map((card) => card.dataset.brand))];
  brands.forEach((brand) => select.add(new Option(brand)));
  label.append(select);
  const grid = document.createElement('div');
  grid.className = 'campaign-grid';
  grid.append(...cards);
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  function filter() {
    cards.forEach((card) => {
      card.hidden = select.selectedIndex !== 0 && card.dataset.brand !== select.value;
    });
    status.textContent = `${cards.filter((card) => !card.hidden).length} campaigns available`;
  }
  select.addEventListener('change', filter);
  block.replaceChildren(label, status, grid);
  filter();
}
