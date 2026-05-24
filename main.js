// === DRIP App - Main JS ===
const API_BASE = 'http://localhost:5000/api';

// Sample outfit data (used when API is offline)
const SAMPLE_OUTFITS = [
  { id: 1, name: 'Urban Chic', category: 'Casual', season: 'Summer', emoji: '🧥', bg: '#f0e6e6', tags: ['Casual', 'City'] },
  { id: 2, name: 'Boardroom Boss', category: 'Formal', season: 'All Year', emoji: '👔', bg: '#d6e8d8', tags: ['Formal', 'Work'] },
  { id: 3, name: 'Weekend Wanderer', category: 'Casual', season: 'Spring', emoji: '👕', bg: '#e6e0f0', tags: ['Relaxed', 'Weekend'] },
  { id: 4, name: 'Golden Hour', category: 'Evening', season: 'Summer', emoji: '👗', bg: '#f5eddc', tags: ['Evening', 'Date Night'] },
];

const SAMPLE_WARDROBE = [
  { id: 1, name: 'White Linen Shirt', category: 'Tops', color: 'White', season: 'Summer', emoji: '👕', worn: 12 },
  { id: 2, name: 'Navy Blazer', category: 'Outerwear', color: 'Navy', season: 'All Year', emoji: '🧥', worn: 8 },
  { id: 3, name: 'Slim Chinos', category: 'Bottoms', color: 'Beige', season: 'All Year', emoji: '👖', worn: 20 },
  { id: 4, name: 'White Sneakers', category: 'Shoes', color: 'White', season: 'Summer', emoji: '👟', worn: 35 },
  { id: 5, name: 'Silk Blouse', category: 'Tops', color: 'Blush', season: 'Spring', emoji: '👚', worn: 5 },
  { id: 6, name: 'Black Trousers', category: 'Bottoms', color: 'Black', season: 'All Year', emoji: '👖', worn: 22 },
  { id: 7, name: 'Chelsea Boots', category: 'Shoes', color: 'Brown', season: 'Fall', emoji: '👢', worn: 15 },
  { id: 8, name: 'Cashmere Sweater', category: 'Tops', color: 'Camel', season: 'Winter', emoji: '🧶', worn: 9 },
];

// ——————————— HOME PAGE ———————————
function renderOutfitsPreview() {
  const container = document.getElementById('outfits-preview');
  if (!container) return;

  container.innerHTML = SAMPLE_OUTFITS.map(o => `
    <div class="mini-outfit-card" onclick="openOutfit(${o.id})">
      <div class="thumb" style="background:${o.bg}">${o.emoji}</div>
      <div class="meta">
        <h4>${o.name}</h4>
        <span>${o.category} · ${o.season}</span>
      </div>
    </div>
  `).join('');
}

function openOutfit(id) { window.location.href = `pages/outfits.html?id=${id}`; }

// ——————————— WARDROBE PAGE ———————————
let activeFilter = 'All';
let wardrobeItems = [...SAMPLE_WARDROBE];

function renderWardrobe(filter = 'All') {
  const grid = document.getElementById('wardrobe-grid');
  if (!grid) return;

  const filtered = filter === 'All' ? wardrobeItems : wardrobeItems.filter(i => i.category === filter);
  grid.innerHTML = filtered.map(item => `
    <div class="wardrobe-item" onclick="showItemDetail(${item.id})">
      <div class="item-image">${item.emoji}</div>
      <div class="item-info">
        <div class="item-name">${item.name}</div>
        <div class="item-details">${item.color} · ${item.season}</div>
        <div class="item-worn">Worn ${item.worn}x</div>
      </div>
    </div>
  `).join('');
}

function filterWardrobe(category, btn) {
  activeFilter = category;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderWardrobe(category);
}

function showAddItemModal() {
  document.getElementById('add-modal').classList.add('open');
}
function closeModal() {
  document.getElementById('add-modal').classList.remove('open');
}

function addItem(event) {
  event.preventDefault();
  const name = document.getElementById('item-name').value;
  const category = document.getElementById('item-category').value;
  const color = document.getElementById('item-color').value;
  const season = document.getElementById('item-season').value;

  const emojis = { Tops: '👕', Bottoms: '👖', Outerwear: '🧥', Shoes: '👟', Accessories: '💍', Dresses: '👗' };
  const newItem = {
    id: wardrobeItems.length + 1,
    name, category, color, season,
    emoji: emojis[category] || '👕',
    worn: 0
  };
  wardrobeItems.push(newItem);
  closeModal();
  renderWardrobe(activeFilter);
  showToast('Item added to wardrobe! ✨');

  // Also send to API
  fetch(`${API_BASE}/wardrobe`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(newItem)
  }).catch(() => {}); // Fail silently if offline
}

function showItemDetail(id) {
  const item = wardrobeItems.find(i => i.id === id);
  if (!item) return;
  alert(`${item.emoji} ${item.name}\n\nCategory: ${item.category}\nColor: ${item.color}\nSeason: ${item.season}\nWorn: ${item.worn} times\n\nCost per wear: estimated`);
}

// ——————————— OUTFITS PAGE ———————————
function renderOutfitsPage() {
  const grid = document.getElementById('outfits-grid');
  if (!grid) return;

  const outfits = [
    ...SAMPLE_OUTFITS,
    { id: 5, name: 'Minimalist Monday', category: 'Casual', season: 'All Year', emoji: '🤍', bg: '#f1efe8', tags: ['Minimal', 'Work'] },
    { id: 6, name: 'Denim Dreams', category: 'Casual', season: 'Spring', emoji: '👖', bg: '#d9e8f5', tags: ['Denim', 'Weekend'] },
  ];

  grid.innerHTML = outfits.map(o => `
    <div class="full-outfit-card">
      <div class="outfit-thumb" style="background:${o.bg}">
        <div class="pieces">${o.emoji}</div>
      </div>
      <div class="outfit-details">
        <h3>${o.name}</h3>
        <div class="tags">${o.tags.map(t => `<span class="tag">${t}</span>`).join('')}</div>
        <div class="outfit-footer">
          <span>${o.category}</span>
          <span>★ ${(4.5 + Math.random() * 0.4).toFixed(1)}</span>
        </div>
      </div>
    </div>
  `).join('');
}

// ——————————— ANALYTICS PAGE ———————————
function renderAnalytics() {
  const bars = document.querySelectorAll('.bar[data-height]');
  bars.forEach(bar => {
    setTimeout(() => { bar.style.height = bar.dataset.height + 'px'; }, 200);
  });
}

// ——————————— AUTH ———————————
function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;

  fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  })
  .then(r => r.json())
  .then(data => {
    if (data.token) {
      localStorage.setItem('drip_token', data.token);
      localStorage.setItem('drip_user', JSON.stringify(data.user));
      showToast('Welcome back! 👋');
      setTimeout(() => { window.location.href = '../index.html'; }, 1000);
    } else {
      showToast('Invalid credentials. Try again.');
    }
  })
  .catch(() => {
    // Demo mode: simulate login
    localStorage.setItem('drip_token', 'demo_token');
    localStorage.setItem('drip_user', JSON.stringify({ name: 'Style User', email }));
    showToast('Logged in (demo mode) 👋');
    setTimeout(() => { window.location.href = '../index.html'; }, 1000);
  });
}

function handleRegister(e) {
  e.preventDefault();
  const name = document.getElementById('name').value;
  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;

  fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password })
  })
  .then(r => r.json())
  .then(data => {
    if (data.token) {
      localStorage.setItem('drip_token', data.token);
      showToast('Account created! Welcome ✨');
      setTimeout(() => { window.location.href = '../index.html'; }, 1000);
    }
  })
  .catch(() => {
    localStorage.setItem('drip_user', JSON.stringify({ name, email }));
    showToast('Registered (demo mode) ✨');
    setTimeout(() => { window.location.href = '../index.html'; }, 1000);
  });
}

// ——————————— UTILITIES ———————————
function showToast(msg) {
  let toast = document.querySelector('.toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.className = 'toast';
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 3000);
}

// ——————————— INIT ———————————
document.addEventListener('DOMContentLoaded', () => {
  renderOutfitsPreview();
  renderWardrobe();
  renderOutfitsPage();
  renderAnalytics();

  const loginForm = document.getElementById('login-form');
  if (loginForm) loginForm.addEventListener('submit', handleLogin);

  const regForm = document.getElementById('register-form');
  if (regForm) regForm.addEventListener('submit', handleRegister);

  const addForm = document.getElementById('add-item-form');
  if (addForm) addForm.addEventListener('submit', addItem);

  // Close modal on overlay click
  const overlay = document.getElementById('add-modal');
  if (overlay) overlay.addEventListener('click', e => {
    if (e.target === overlay) closeModal();
  });

  // Navbar active state
  const path = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(link => {
    link.classList.remove('active');
    if (link.getAttribute('href') && path.includes(link.getAttribute('href').replace('../', ''))) {
      link.classList.add('active');
    }
  });
});
