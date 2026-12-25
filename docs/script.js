const menuButton = document.querySelector('.menu-toggle');
const navigation = document.querySelector('.main-nav');

if (menuButton && navigation) {
  menuButton.addEventListener('click', () => {
    const isOpen = navigation.classList.toggle('open');
    menuButton.setAttribute('aria-expanded', String(isOpen));
  });

  navigation.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      navigation.classList.remove('open');
      menuButton.setAttribute('aria-expanded', 'false');
    });
  });
}

// Interactive hero workspace preview tabs & sidebar items
const previewTabs = document.querySelectorAll('.preview-tab');
const previewPanels = document.querySelectorAll('.preview-panel');
const previewItems = document.querySelectorAll('.ps-item');

function activatePreviewTab(target) {
  previewTabs.forEach((tab) => {
    const active = tab.dataset.tab === target;
    tab.classList.toggle('is-active', active);
    tab.setAttribute('aria-selected', String(active));
  });

  previewPanels.forEach((panel) => {
    const active = panel.dataset.panel === target;
    panel.classList.toggle('is-active', active);
    panel.hidden = !active;
  });

  previewItems.forEach((item) => {
    item.classList.toggle('active', item.dataset.previewItem === target);
  });
}

previewTabs.forEach((tab) => {
  tab.addEventListener('click', () => activatePreviewTab(tab.dataset.tab));
});

previewItems.forEach((item) => {
  item.addEventListener('click', () => activatePreviewTab(item.dataset.previewItem));
});

const year = document.querySelector('#current-year');
if (year) year.textContent = new Date().getFullYear();

const revealItems = document.querySelectorAll('.reveal');
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(
    (entries, activeObserver) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          activeObserver.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1 }
  );

  revealItems.forEach((item) => observer.observe(item));
} else {
  revealItems.forEach((item) => item.classList.add('is-visible'));
}