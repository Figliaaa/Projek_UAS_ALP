/* Small UI helpers: toasts, confirmations, and flying-cart animation */
window.toastContainer = null;
function ensureToastContainer(){
    if (!window.toastContainer){
        window.toastContainer = document.createElement('div');
        window.toastContainer.className = 'toast-wrap';
        document.body.appendChild(window.toastContainer);
    }
    return window.toastContainer;
}

function showToast(message, timeout=2200){
    const wrap = ensureToastContainer();
    const t = document.createElement('div');
    t.className = 'toast';
    t.textContent = message;
    wrap.appendChild(t);
    setTimeout(()=>{ t.style.opacity = '0'; t.style.transform='translateY(12px)'; }, timeout-400);
    setTimeout(()=>{ try{ wrap.removeChild(t);}catch(e){} }, timeout);
}

function updateCartBadge(delta){
    try{
        const el = document.querySelector('.cart-badge');
        if (!el) return;
        const n = parseInt(el.textContent)||0;
        el.textContent = Math.max(0, n + (delta||1));
    }catch(e){}
}

// Confirmation modal (replaces native confirm for accessibility)
function showConfirmModal(message){
    return new Promise((resolve)=>{
        const modal = document.getElementById('confirm-modal');
        const msgEl = document.getElementById('confirm-message');
        const okBtn = document.getElementById('confirm-ok');
        const cancelBtn = document.getElementById('confirm-cancel');
        msgEl.textContent = message;
        modal.style.display = 'flex';
        modal.setAttribute('aria-hidden','false');
        // focus management
        okBtn.focus();
        const cleanup = ()=>{
            modal.style.display='none';
            modal.setAttribute('aria-hidden','true');
            okBtn.removeEventListener('click', onOk);
            cancelBtn.removeEventListener('click', onCancel);
        };
        const onOk = ()=>{ cleanup(); resolve(true); };
        const onCancel = ()=>{ cleanup(); resolve(false); };
        okBtn.addEventListener('click', onOk);
        cancelBtn.addEventListener('click', onCancel);
    });
}

document.addEventListener('click', async function(e){
    const el = e.target.closest('[data-confirm]');
    if (!el) return;
    e.preventDefault();
    const msg = el.getAttribute('data-confirm') || 'Are you sure?';
    const ok = await showConfirmModal(msg);
    if (!ok) return;
    // proceed: if anchor, navigate; if button in form, submit; else trigger click action
    if (el.tagName === 'A'){
        window.location.href = el.href;
    } else if (el.tagName === 'BUTTON' || el.type === 'submit'){
        const form = el.closest('form');
        if (form) form.submit();
    } else {
        // fallback: trigger original click after small delay
        setTimeout(()=> el.click(), 50);
    }
});

// Animate an image flying to the cart (selector of image and target coords)
function animateImageToCart(imgEl){
    if (!imgEl) return;
    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const rect = imgEl.getBoundingClientRect();
    const clone = imgEl.cloneNode(true);
    clone.className = 'flying-img';
    clone.style.width = rect.width + 'px';
    clone.style.height = rect.height + 'px';
    clone.style.left = rect.left + 'px';
    clone.style.top = rect.top + 'px';
    document.body.appendChild(clone);
    const cartX = window.innerWidth - 40; // bottom-right
    const cartY = window.innerHeight - 40;
    if (reduce){
      // simple fade then remove
      clone.style.transition = 'opacity .3s';
      clone.style.opacity = '0.6';
      setTimeout(()=>{ try{ document.body.removeChild(clone);}catch(e){} }, 350);
      return;
    }
    requestAnimationFrame(()=>{
        clone.style.transform = `translate(${cartX - rect.left}px, ${cartY - rect.top}px) scale(.18)`;
        clone.style.opacity = '0.4';
    });
    setTimeout(()=>{ try{ document.body.removeChild(clone);}catch(e){} }, 700);
}

// Generic add-to-cart helper used by templates
async function postAddToCart(payload, imgEl){
    try{
        const res = await fetch('/cart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        // If the backend returned JSON (normal API response)
        const ctype = res.headers.get('content-type') || '';
            if (res.ok && ctype.includes('application/json')){
            const data = await res.json().catch(()=>({}));
            if (data && data.ok){
                showToast('Added to cart');
                    updateCartBadge(1);
                if (imgEl) animateImageToCart(imgEl);
                return true;
            }
            showToast(data.error || 'Failed to add to cart');
            return false;
        }

        // If response is a redirect to login or an HTML page (guest), fall back to client-side cart
            if (res.redirected || !ctype.includes('application/json')){
            const cart = JSON.parse(localStorage.getItem('cart')||'[]');
            cart.push(payload);
            localStorage.setItem('cart', JSON.stringify(cart));
            showToast('Added to cart (guest)');
                updateCartBadge(1);
            if (imgEl) animateImageToCart(imgEl);
            return true;
        }

        // Fallback: attempt to parse JSON error
        const data = await res.json().catch(()=>({}));
        showToast(data.error || 'Failed to add to cart');
        return false;
    }catch(err){
        // Network error: fallback to localStorage
        const cart = JSON.parse(localStorage.getItem('cart')||'[]');
        cart.push(payload);
        localStorage.setItem('cart', JSON.stringify(cart));
        showToast('Added to cart (offline)');
        updateCartBadge(1);
        if (imgEl) animateImageToCart(imgEl);
        return true;
    }
}

// Expose functions globally
window.showToast = showToast;
window.postAddToCart = postAddToCart;

// Convenience frontend helpers to avoid complex inline JS and to surface errors
window.addProductToCart = async function(productId, imgId){
    try{
        const qtyEl = document.getElementById('qty-' + productId);
        const qty = qtyEl ? parseInt(qtyEl.value)||1 : 1;
        const colorEl = document.getElementById('color-' + productId);
        const color = colorEl ? colorEl.value : null;
        let variantStock = null;
        if (colorEl){
            const opt = colorEl.options[colorEl.selectedIndex];
            variantStock = opt ? parseInt(opt.getAttribute('data-stock')) : null;
        }
        if (variantStock === null){
            // try to read from data attribute on card
            const card = document.querySelector('[data-product-id="' + productId + '"]');
            variantStock = card ? parseInt(card.getAttribute('data-stock')) : null;
        }
        const imgEl = imgId ? document.getElementById(imgId) : null;
        const payload = { type: 'product', id: productId, name: document.querySelector('[data-product-id="'+productId+'"] h3')?.textContent || '', price: parseFloat(document.querySelector('[data-product-id="'+productId+'"]')?.getAttribute('data-price') || 0), qty: qty, stock: variantStock || 0, color: color };
        const ok = await postAddToCart(payload, imgEl);
        if (!ok) showToast('Unable to add product to cart');
        return ok;
    }catch(err){ console.error('addProductToCart', err); showToast('Error'); return false; }
}

window.addServiceToCart = async function(serviceId){
    try{
        const empEl = document.getElementById('employee-' + serviceId);
        const empVal = empEl ? empEl.value : null;
        const employee_id = empVal ? parseInt(empVal) : null;
        const card = document.querySelector('[data-service-id="' + serviceId + '"]');
        const name = card ? card.querySelector('h3')?.textContent || '' : '';
        const price = parseFloat(card ? card.getAttribute('data-price')||0 : 0);
        const payload = { type: 'service', id: serviceId, name: name, price: price, qty: 1, employee_id: employee_id };
        const ok = await postAddToCart(payload, null);
        if (!ok) showToast('Unable to add service to cart');
        return ok;
    }catch(err){ console.error('addServiceToCart', err); showToast('Error'); return false; }
}

// Merge localStorage guest cart into session cart after login
document.addEventListener('DOMContentLoaded', function(){
    try{
        if (window.isAuthenticated){
            const raw = localStorage.getItem('cart');
            if (raw){
                const items = JSON.parse(raw || '[]');
                (async ()=>{
                    for (const it of items){
                        // attempt to post each item to server
                        await postAddToCart(it, null);
                    }
                    localStorage.removeItem('cart');
                })();
            }
        }
    }catch(e){/* ignore */}
});

