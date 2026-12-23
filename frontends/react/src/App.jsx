import { useEffect, useMemo, useState } from 'react';
import { api, money } from './api.js';
import ProductSwiper from './ProductSwiper.jsx';

const emptyCart = { items: [], total: 0 };

export default function App() {
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState(emptyCart);
  const [orders, setOrders] = useState([]);
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [page, setPage] = useState('shop');
  const [authMode, setAuthMode] = useState('login');
  const [form, setForm] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const swiperProducts = useMemo(() => {
    const midpoint = Math.ceil(products.length / 2);
    return [products.slice(0, midpoint), products.slice(midpoint)];
  }, [products]);

  async function refreshPrivateData() {
    const [nextCart, nextOrders] = await Promise.all([api('cart/'), api('orders/')]);
    setCart(nextCart);
    setOrders(nextOrders);
  }

  useEffect(() => {
    api('csrf/')
      .then(() => Promise.all([
        api('products/').then(setProducts),
        api('auth/me/').then(async (currentUser) => {
          setUser(currentUser);
          await refreshPrivateData();
        }).catch((reason) => {
          if (!String(reason.message).includes('credentials')) throw reason;
        }),
      ]))
      .catch((reason) => setError(reason.message))
      .finally(() => setReady(true));
  }, []);

  async function run(action) {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setBusy(false);
    }
  }

  async function submitAuth(event) {
    event.preventDefault();
    await run(async () => {
      const path = authMode === 'login' ? 'auth/login/' : 'auth/register/';
      const current = await api(path, { method: 'POST', body: JSON.stringify(form) });
      setUser(current);
      await refreshPrivateData();
      setForm({});
    });
  }

  async function addProduct(productId) {
    await run(async () => setCart(await api('cart/', {
      method: 'POST',
      body: JSON.stringify({ product_id: productId, quantity: '1' }),
    })));
  }

  async function updateQuantity(productId, quantity) {
    await run(async () => setCart(await api(`cart/items/${productId}/`, {
      method: 'PATCH',
      body: JSON.stringify({ quantity }),
    })));
  }

  async function removeProduct(productId) {
    await run(async () => setCart(await api(`cart/items/${productId}/`, {
      method: 'DELETE',
    })));
  }

  async function checkout(event) {
    event.preventDefault();
    await run(async () => {
      await api('orders/checkout/', { method: 'POST', body: JSON.stringify(form) });
      setForm({});
      await refreshPrivateData();
      setPage('orders');
    });
  }

  async function showAdminOrders() {
    await run(async () => {
      setOrders(await api('admin/orders/'));
      setPage('admin');
    });
  }

  async function logout() {
    await run(async () => {
      await api('auth/logout/', { method: 'POST' });
      setUser(null);
      setCart(emptyCart);
      setOrders([]);
      setPage('shop');
    });
  }

  if (!user) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <a className="brand" href="/">🧺 Yangi Savat</a>
          <p className="eyebrow">KUNDALIK XARIDLAR</p>
          <h1>{authMode === 'login' ? 'Xush kelibsiz' : 'Hisob yarating'}</h1>
          <p className="muted">Do‘konni ko‘rish va buyurtma berish uchun kiring.</p>
          {error && <p className="notice error">{error}</p>}
          <form onSubmit={submitAuth} className="stack">
            {authMode === 'register' && <>
              <label>Ismingiz<input required value={form.first_name || ''} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></label>
              <label>Email<input type="email" value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
            </>}
            <label>Foydalanuvchi nomi<input required autoComplete="username" value={form.username || ''} onChange={(e) => setForm({ ...form, username: e.target.value })} /></label>
            <label>Parol<input required type="password" autoComplete={authMode === 'login' ? 'current-password' : 'new-password'} value={form.password || ''} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
            <button className="primary" disabled={busy || !ready}>{ready ? (authMode === 'login' ? 'Kirish' : 'Ro‘yxatdan o‘tish') : 'Yuklanmoqda...'}</button>
          </form>
          <button className="link-button" onClick={() => { setError(''); setAuthMode(authMode === 'login' ? 'register' : 'login'); }}>
            {authMode === 'login' ? 'Hisobingiz yo‘qmi? Ro‘yxatdan o‘ting' : 'Hisobingiz bormi? Kiring'}
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="/" onClick={(event) => { event.preventDefault(); setPage('shop'); }}>🧺 Yangi Savat</a>
        <nav>
          <button className={page === 'shop' ? 'nav-active' : ''} onClick={() => setPage('shop')}>Mahsulotlar</button>
          <button className={page === 'cart' ? 'nav-active' : ''} onClick={() => setPage('cart')}>Savat <span className="count">{cart.items.length}</span></button>
          <button className={page === 'orders' ? 'nav-active' : ''} onClick={() => { setPage('orders'); run(refreshPrivateData); }}>Buyurtmalar</button>
          {user.is_staff && <button onClick={showAdminOrders}>Admin buyurtmalari</button>}
        </nav>
        <div className="account"><span>Salom, {user.first_name || user.username}</span><button className="quiet" onClick={logout}>Chiqish</button></div>
      </header>
      {error && <p className="notice error">{error}</p>}
      {page === 'shop' && <>
        <section className="hero"><div><p className="eyebrow">YANGI SAVAT</p><h1>Yangi mahsulotlar,<br />oson xarid.</h1><p>Har kunlik mahsulotlar — bir savatda.</p><button className="primary" onClick={() => document.getElementById('catalog').scrollIntoView({ behavior: 'smooth' })}>Mahsulotlarni ko‘rish <span>↓</span></button></div><div className="hero-art" aria-hidden="true">🥬<span>🍊</span><i>🥖</i></div></section>
        <section id="catalog"><div className="section-title"><div><p className="eyebrow">BIZNING TANLOV</p><h2>Mahsulotlar</h2></div><span>{products.length} xil mahsulot</span></div>
          {products.length === 0
            ? <p className="muted">Hozircha mahsulotlar yo‘q.</p>
            : swiperProducts.map((group, index) => group.length > 0 && (
              <ProductSwiper
                key={index}
                products={group}
                onAdd={addProduct}
                busy={busy}
              />
            ))}
        </section>
      </>}
      {page === 'cart' && <section className="page-section"><p className="eyebrow">YANGI SAVAT</p><h1>Savatingiz</h1>{cart.items.length === 0 ? <div className="empty"><p>Savatingiz hozircha bo‘sh.</p><button className="primary" onClick={() => setPage('shop')}>Mahsulot tanlash</button></div> : <div className="cart-layout"><div className="cart-list">{cart.items.map((item) =>       <article className="cart-row" key={item.product.id}><span className="cart-emoji">{item.product.emoji}</span><div className="cart-name"><strong>{item.product.name}</strong><small>{money(item.product.price)} / {item.product.unit}</small>{!item.available && <small className="error-text">Ombordagi miqdor yetarli emas</small>}</div><input aria-label={`${item.product.name} miqdori`} type="number" min="0.01" step={item.product.unit === 'dona' ? '1' : '0.01'} defaultValue={item.quantity} onBlur={(event) => updateQuantity(item.product.id, event.target.value)} /><strong>{money(item.line_total)}</strong><button className="remove" aria-label="Olib tashlash" onClick={() => removeProduct(item.product.id)}>×</button></article>)}<div className="cart-total"><span>Savat jami</span><strong>{money(cart.total)}</strong></div></div><form className="checkout" onSubmit={checkout}><h2>Buyurtmani rasmiylashtirish</h2><label>Ismingiz<input required maxLength="120" value={form.customer_name || ''} onChange={(e) => setForm({ ...form, customer_name: e.target.value })} /></label><label>Telefon raqamingiz<input required maxLength="30" value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label><label>Yetkazish usuli<select value={form.delivery_method || 'pickup'} onChange={(e) => setForm({ ...form, delivery_method: e.target.value })}><option value="pickup">Do‘kondan olib ketish</option><option value="courier">Kuryer orqali</option></select></label>{form.delivery_method === 'courier' && <label>Manzil<input required maxLength="255" value={form.delivery_address || ''} onChange={(e) => setForm({ ...form, delivery_address: e.target.value })} /></label>}<button className="primary" disabled={busy || cart.items.some((item) => !item.available)}>Buyurtmani tasdiqlash</button></form></div>}</section>}
      {(page === 'orders' || page === 'admin') && <section className="page-section"><p className="eyebrow">{page === 'admin' ? 'BOSHQARUV' : 'XARIDLAR TARIXI'}</p><h1>{page === 'admin' ? 'Barcha buyurtmalar' : 'Buyurtmalarim'}</h1>{orders.length === 0 ? <p className="muted">Buyurtmalar topilmadi.</p> : <div className="orders-list">{orders.map((order) => <article className="order-row" key={order.id}><span className="order-emoji">{order.product.emoji}</span><div><strong>{order.product.name}</strong><small>{new Date(order.created_at).toLocaleString('uz-UZ')} · {order.delivery_method_label}</small><small>{order.quantity} {order.product.unit} × {money(order.unit_price)}</small>{page === 'admin' && <small>{order.customer_name} · {order.phone}</small>}</div><strong>{money(order.total_price)}</strong></article>)}</div>}</section>}
      <footer>© 2026 Yangi Savat <span>Vue + React</span></footer>
    </main>
  );
}
