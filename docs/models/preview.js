const panel = document.querySelector('.ll-model');
const details = panel.querySelector('details');
const viewer = panel.querySelector('model-viewer');
const [status, failure, help] = details.querySelectorAll('p');

function unavailable() {
  viewer.style.display = 'none';
  status.textContent = failure.textContent;
}

async function preview() {
  if (!details.open) return;
  details.removeEventListener('toggle', preview);
  viewer.addEventListener('error', unavailable);
  viewer.addEventListener('load', () => {
    status.textContent = help.textContent;
  });
  try {
    await import('./model-viewer-4.1.0.min.js');
    viewer.src = panel.querySelector('a[href$=".glb"]').href;
  } catch {
    unavailable();
  }
}

// A direct preview link is an explicit request to load the model.
function openPreview() {
  if (location.hash === '#3d-models') details.open = true;
}
details.addEventListener('toggle', preview);
window.addEventListener('hashchange', openPreview);
openPreview();
