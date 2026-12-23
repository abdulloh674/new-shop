<script setup>
import { computed, onMounted, ref } from 'vue';
import { api, money } from './api.js';
import ProductSwiper from './ProductSwiper.vue';

const products = ref([]);
const cart = ref({ items: [], total: 0 });
const orders = ref([]);
const user = ref(null);
const ready = ref(false);
const page = ref('shop');
const authMode = ref('login');
const form = ref({});
const error = ref('');
const busy = ref(false);

const productGroups = computed(() => {
  const midpoint = Math.ceil(products.value.length / 2);
  return [
    products.value.slice(0, midpoint),
    products.value.slice(midpoint),
  ].filter((group) => group.length > 0);
});

async function refreshPrivateData() {
  const [nextCart, nextOrders] = await Promise.all([api('cart/'), api('orders/')]);
  cart.value = nextCart;
  orders.value = nextOrders;
}

onMounted(async () => {
  try {
    await api('csrf/');
    products.value = await api('products/');
    try {
      user.value = await api('auth/me/');
      await refreshPrivateData();
    } catch (reason) {
      if (!String(reason.message).includes('credentials')) throw reason;
    }
  } catch (reason) {
    error.value = reason.message;
  } finally {
    ready.value = true;
  }
});

async function run(action) {
  busy.value = true;
  error.value = '';
  try {
    await action();
  } catch (reason) {
    error.value = reason.message;
  } finally {
    busy.value = false;
  }
}

function updateField(key, value) {
  form.value = { ...form.value, [key]: value };
}

async function submitAuth() {
  await run(async () => {
    const path = authMode.value === 'login' ? 'auth/login/' : 'auth/register/';
    user.value = await api(path, { method: 'POST', body: JSON.stringify(form.value) });
    await refreshPrivateData();
    form.value = {};
  });
}

async function addProduct(productId) {
  await run(async () => {
    cart.value = await api('cart/', {
      method: 'POST',
      body: JSON.stringify({ product_id: productId, quantity: '1' }),
    });
  });
}

async function updateQuantity(productId, quantity) {
  await run(async () => {
    cart.value = await api(`cart/items/${productId}/`, {
      method: 'PATCH',
      body: JSON.stringify({ quantity }),
    });
  });
}

async function removeProduct(productId) {
  await run(async () => {
    cart.value = await api(`cart/items/${productId}/`, { method: 'DELETE' });
  });
}

async function checkout() {
  await run(async () => {
    await api('orders/checkout/', { method: 'POST', body: JSON.stringify(form.value) });
    form.value = {};
    await refreshPrivateData();
    page.value = 'orders';
  });
}

async function showOrders() {
  page.value = 'orders';
  await run(refreshPrivateData);
}

async function showAdminOrders() {
  await run(async () => {
    orders.value = await api('admin/orders/');
    page.value = 'admin';
  });
}

function scrollToCatalog() {
  document.getElementById('catalog')?.scrollIntoView({ behavior: 'smooth' });
}

async function logout() {
  await run(async () => {
    await api('auth/logout/', { method: 'POST' });
    user.value = null;
    cart.value = { items: [], total: 0 };
    orders.value = [];
    page.value = 'shop';
  });
}
</script>

<template>
  <main v-if="!user" class="auth-page">
    <section class="auth-card">
      <a class="brand" href="/">🧺 Yangi Savat</a>
      <p class="eyebrow">KUNDALIK XARIDLAR</p>
      <h1>{{ authMode === 'login' ? 'Xush kelibsiz' : 'Hisob yarating' }}</h1>
      <p class="muted">Do‘konni ko‘rish va buyurtma berish uchun kiring.</p>
      <p v-if="error" class="notice error">{{ error }}</p>
      <form class="stack" @submit.prevent="submitAuth">
        <template v-if="authMode === 'register'">
          <label>Ismingiz<input required :value="form.first_name || ''" @input="updateField('first_name', $event.target.value)" /></label>
          <label>Email<input type="email" :value="form.email || ''" @input="updateField('email', $event.target.value)" /></label>
        </template>
        <label>Foydalanuvchi nomi<input required autocomplete="username" :value="form.username || ''" @input="updateField('username', $event.target.value)" /></label>
        <label>Parol<input required type="password" :autocomplete="authMode === 'login' ? 'current-password' : 'new-password'" :value="form.password || ''" @input="updateField('password', $event.target.value)" /></label>
        <button class="primary" :disabled="busy || !ready">{{ ready ? (authMode === 'login' ? 'Kirish' : 'Ro‘yxatdan o‘tish') : 'Yuklanmoqda...' }}</button>
      </form>
      <button class="link-button" @click="authMode = authMode === 'login' ? 'register' : 'login'; error = ''">
        {{ authMode === 'login' ? 'Hisobingiz yo‘qmi? Ro‘yxatdan o‘ting' : 'Hisobingiz bormi? Kiring' }}
      </button>
    </section>
  </main>

  <main v-else class="shell">
    <header class="topbar">
      <a class="brand" href="/" @click.prevent="page = 'shop'">🧺 Yangi Savat</a>
      <nav>
        <button :class="{ 'nav-active': page === 'shop' }" @click="page = 'shop'">Mahsulotlar</button>
        <button :class="{ 'nav-active': page === 'cart' }" @click="page = 'cart'">Savat <span class="count">{{ cart.items.length }}</span></button>
        <button :class="{ 'nav-active': page === 'orders' }" @click="showOrders">Buyurtmalar</button>
        <button v-if="user.is_staff" @click="showAdminOrders">Admin buyurtmalari</button>
      </nav>
      <div class="account"><span>Salom, {{ user.first_name || user.username }}</span><button class="quiet" @click="logout">Chiqish</button></div>
    </header>
    <p v-if="error" class="notice error">{{ error }}</p>

    <template v-if="page === 'shop'">
      <section class="hero">
        <div><p class="eyebrow">YANGI SAVAT</p><h1>Yangi mahsulotlar,<br />oson xarid.</h1><p>Har kunlik mahsulotlar — bir savatda.</p><button class="primary" @click="scrollToCatalog">Mahsulotlarni ko‘rish <span>↓</span></button></div>
        <div class="hero-art" aria-hidden="true">🥬<span>🍊</span><i>🥖</i></div>
      </section>
      <section id="catalog">
        <div class="section-title"><div><p class="eyebrow">BIZNING TANLOV</p><h2>Mahsulotlar</h2></div><span>{{ products.length }} xil mahsulot</span></div>
        <p v-if="!products.length" class="muted">Hozircha mahsulotlar yo‘q.</p>
        <template v-else>
          <ProductSwiper
            v-for="(group, index) in productGroups"
            :key="index"
            :products="group"
            :on-add="addProduct"
            :busy="busy"
          />
        </template>
      </section>
    </template>

    <section v-else-if="page === 'cart'" class="page-section">
      <p class="eyebrow">YANGI SAVAT</p><h1>Savatingiz</h1>
      <div v-if="!cart.items.length" class="empty"><p>Savatingiz hozircha bo‘sh.</p><button class="primary" @click="page = 'shop'">Mahsulot tanlash</button></div>
      <div v-else class="cart-layout">
        <div class="cart-list">
          <article v-for="item in cart.items" :key="item.product.id" class="cart-row">
            <span class="cart-emoji">{{ item.product.emoji }}</span>
            <div class="cart-name"><strong>{{ item.product.name }}</strong><small>{{ money(item.product.price) }} / {{ item.product.unit }}</small><small v-if="!item.available" class="error-text">Ombordagi miqdor yetarli emas</small></div>
            <input :aria-label="`${item.product.name} miqdori`" type="number" min="0.01" :step="item.product.unit === 'dona' ? '1' : '0.01'" :value="item.quantity" @change="updateQuantity(item.product.id, $event.target.value)" />
            <strong>{{ money(item.line_total) }}</strong><button class="remove" aria-label="Olib tashlash" @click="removeProduct(item.product.id)">×</button>
          </article>
          <div class="cart-total"><span>Savat jami</span><strong>{{ money(cart.total) }}</strong></div>
        </div>
        <form class="checkout" @submit.prevent="checkout">
          <h2>Buyurtmani rasmiylashtirish</h2>
          <label>Ismingiz<input required maxlength="120" :value="form.customer_name || ''" @input="updateField('customer_name', $event.target.value)" /></label>
          <label>Telefon raqamingiz<input required maxlength="30" :value="form.phone || ''" @input="updateField('phone', $event.target.value)" /></label>
          <label>Yetkazish usuli<select :value="form.delivery_method || 'pickup'" @change="updateField('delivery_method', $event.target.value)"><option value="pickup">Do‘kondan olib ketish</option><option value="courier">Kuryer orqali</option></select></label>
          <label v-if="form.delivery_method === 'courier'">Manzil<input required maxlength="255" :value="form.delivery_address || ''" @input="updateField('delivery_address', $event.target.value)" /></label>
          <button class="primary" :disabled="busy || cart.items.some((item) => !item.available)">Buyurtmani tasdiqlash</button>
        </form>
      </div>
    </section>

    <section v-else class="page-section">
      <p class="eyebrow">{{ page === 'admin' ? 'BOSHQARUV' : 'XARIDLAR TARIXI' }}</p>
      <h1>{{ page === 'admin' ? 'Barcha buyurtmalar' : 'Buyurtmalarim' }}</h1>
      <p v-if="!orders.length" class="muted">Buyurtmalar topilmadi.</p>
      <div v-else class="orders-list">
        <article v-for="order in orders" :key="order.id" class="order-row">
          <span class="order-emoji">{{ order.product.emoji }}</span>
          <div><strong>{{ order.product.name }}</strong><small>{{ new Date(order.created_at).toLocaleString('uz-UZ') }} · {{ order.delivery_method_label }}</small><small>{{ order.quantity }} {{ order.product.unit }} × {{ money(order.unit_price) }}</small><small v-if="page === 'admin'">{{ order.customer_name }} · {{ order.phone }}</small></div>
          <strong>{{ money(order.total_price) }}</strong>
        </article>
      </div>
    </section>
    <footer>© 2026 Yangi Savat <span>Vue + React</span></footer>
  </main>
</template>
