// main.js - small UI helpers (kept minimal)
document.addEventListener('DOMContentLoaded', function () {
  // Example: auto-hide alerts after few seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(a => {
    setTimeout(() => { a.classList.add('fade'); a.addEventListener('transitionend', ()=>a.remove()); }, 7000);
  });
});
