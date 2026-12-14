import catalog from '../../blocks/campaign-catalog/campaign-catalog.js';
import banner from '../../blocks/campaign-banner/campaign-banner.js';
import action from '../../blocks/campaign-action/campaign-action.js';
import image from '../../blocks/campaign-image/campaign-image.js';
import enquiry from '../../blocks/campaign-enquiry/campaign-enquiry.js';

Object.entries({
  banner, action, image, enquiry, catalog,
}).forEach(([name, decorate]) => {
  document.querySelectorAll(`.campaign-${name}`).forEach(decorate);
});
document.documentElement.dataset.previewReady = 'true';
