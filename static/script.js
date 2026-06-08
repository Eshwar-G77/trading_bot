document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const orderForm = document.getElementById('order-form');
    const orderTypeSelect = document.getElementById('order-type');
    const priceGroup = document.getElementById('price-group');
    const stopPriceGroup = document.getElementById('stop-price-group');
    const sideBtns = document.querySelectorAll('.side-btn');
    const submitBtn = document.getElementById('submit-btn');
    const logContainer = document.getElementById('log-container');
    const connDot = document.getElementById('conn-dot');
    const connText = document.getElementById('conn-text');
    const walletBalance = document.getElementById('wallet-balance');
    const priceInput = document.getElementById('price');
    const stopPriceInput = document.getElementById('stop-price');

    let currentSide = 'BUY';

    // Helper: Add log entry
    function addLog(message, type = 'system') {
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;
        
        const now = new Date();
        const timeStr = `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}:${now.getSeconds().toString().padStart(2, '0')}`;
        
        entry.innerHTML = `
            <span class="time">${timeStr}</span>
            <span class="message">${message}</span>
        `;
        
        logContainer.prepend(entry);
    }

    // Dynamic Form Fields based on Order Type
    orderTypeSelect.addEventListener('change', (e) => {
        const type = e.target.value;
        if (type === 'MARKET') {
            priceGroup.style.display = 'none';
            stopPriceGroup.style.display = 'none';
            priceInput.required = false;
            stopPriceInput.required = false;
        } else if (type === 'LIMIT') {
            priceGroup.style.display = 'flex';
            stopPriceGroup.style.display = 'none';
            priceInput.required = true;
            stopPriceInput.required = false;
        } else if (type === 'STOP') {
            priceGroup.style.display = 'flex';
            stopPriceGroup.style.display = 'flex';
            priceInput.required = true;
            stopPriceInput.required = true;
        }
    });

    // Side Selection (Buy / Sell)
    sideBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            sideBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentSide = btn.dataset.side;

            if (currentSide === 'BUY') {
                submitBtn.className = 'submit-btn buy-btn';
                submitBtn.textContent = 'Buy / Long';
            } else {
                submitBtn.className = 'submit-btn sell-btn';
                submitBtn.textContent = 'Sell / Short';
            }
        });
    });

    // Fetch initial status and balance
    async function fetchStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            
            if (res.ok) {
                connDot.className = 'dot green';
                connText.textContent = 'Connected (Testnet)';
                walletBalance.textContent = parseFloat(data.balance).toFixed(2);
                addLog(`Successfully connected to Binance. Balance: ${data.balance} USDT`);
            } else {
                throw new Error(data.detail);
            }
        } catch (error) {
            connDot.className = 'dot red';
            connText.textContent = 'Disconnected';
            addLog(`Connection failed: ${error.message}`, 'error');
        }
    }

    // Place Order Submission
    orderForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const payload = {
            symbol: document.getElementById('symbol').value.toUpperCase(),
            side: currentSide,
            order_type: orderTypeSelect.value,
            quantity: parseFloat(document.getElementById('quantity').value)
        };

        if (orderTypeSelect.value === 'LIMIT' || orderTypeSelect.value === 'STOP') {
            payload.price = parseFloat(priceInput.value);
        }
        if (orderTypeSelect.value === 'STOP') {
            payload.stop_price = parseFloat(stopPriceInput.value);
        }

        submitBtn.disabled = true;
        submitBtn.style.opacity = '0.7';

        try {
            addLog(`Submitting ${payload.order_type} ${payload.side} order...`, 'system');
            
            const res = await fetch('/api/order', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            
            const data = await res.json();
            
            if (res.ok) {
                const orderData = data.data;
                addLog(`Success! Order ID: ${orderData.orderId} [Status: ${orderData.status}]`, 'success');
                
                // Save to History
                saveOrderToHistory({
                    time: new Date().toLocaleString(),
                    symbol: orderData.symbol,
                    side: orderData.side,
                    type: orderData.type,
                    price: parseFloat(orderData.price) || payload.price || 'MARKET',
                    quantity: orderData.origQty || payload.quantity,
                    status: orderData.status,
                    orderId: orderData.orderId
                });

                // Refresh balance
                fetchStatus();
            } else {
                throw new Error(data.detail || 'Unknown error occurred');
            }
        } catch (error) {
            addLog(`Error: ${error.message}`, 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.style.opacity = '1';
        }
    });

    // --- Order History Logic ---
    const historyBody = document.getElementById('history-body');
    let orderHistory = [];

    function loadHistory() {
        const stored = localStorage.getItem('binance_bot_history');
        if (stored) {
            try {
                orderHistory = JSON.parse(stored);
                renderHistory();
            } catch (e) {
                console.error("Failed to parse history from localStorage", e);
            }
        }
    }

    function saveOrderToHistory(order) {
        orderHistory.unshift(order); // Add to beginning
        // Keep max 50 recent trades
        if (orderHistory.length > 50) {
            orderHistory.pop();
        }
        localStorage.setItem('binance_bot_history', JSON.stringify(orderHistory));
        renderHistory();
    }

    function renderHistory() {
        historyBody.innerHTML = '';
        if (orderHistory.length === 0) {
            historyBody.innerHTML = `<tr><td colspan="8" style="text-align: center; color: var(--text-dim);">No orders yet.</td></tr>`;
            return;
        }

        orderHistory.forEach(order => {
            const sideClass = order.side === 'BUY' ? 'side-buy' : 'side-sell';
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td style="color: var(--text-dim);">${order.time}</td>
                <td style="font-weight: 600;">${order.symbol}</td>
                <td class="${sideClass}">${order.side}</td>
                <td>${order.type}</td>
                <td>${order.price}</td>
                <td>${order.quantity}</td>
                <td style="color: #FCD535;">${order.status}</td>
                <td style="color: var(--text-dim); font-size: 12px;">${order.orderId}</td>
            `;
            historyBody.appendChild(tr);
        });
    }

    // Initial load
    fetchStatus();
    loadHistory();
});
