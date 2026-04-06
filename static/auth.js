// auth.js

function setMessage(text, type = '') {
    const authMessage = document.getElementById('authMessage');
    if (!authMessage) return;

    authMessage.textContent = text;
    authMessage.classList.remove('error', 'success');
    if (type) authMessage.classList.add(type);
}

async function requestJson(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...(options.headers || {})
        },
        credentials: 'include'  
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.message || data.error || 'Request failed');
    }
    return data;
}

function saveSession(payload) {
    if (!payload?.user) return;
    localStorage.setItem('chessAuth', JSON.stringify({
        token: payload.token || 'session',
        user: payload.user
    }));
}

function clearSession() {
    localStorage.removeItem('chessAuth');
}

function getResetParams() {
    const params = new URLSearchParams(window.location.search);
    return {
        uid: params.get('uid') || '',
        token: params.get('token') || ''
    };
}

// ---------------------------
// Login Form
// ---------------------------
function bindLoginForm() {
    const loginForm = document.getElementById('loginForm');
    if (!loginForm) return;

    loginForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const email = document.getElementById('loginEmail').value.trim();
        const password = document.getElementById('loginPassword').value;

        setMessage('Signing in...');

        try {
            const data = await requestJson('/api/login', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });

            saveSession(data);

            setMessage(data.message, 'success');
            setTimeout(() => {
                window.location.replace('chess.html');  // redirect to chess game
            }, 500);
        } catch (error) {
            setMessage(error.message, 'error');
        }
    });
}

// ---------------------------
// Register Form
// ---------------------------
function bindRegisterForm() {
    const registerForm = document.getElementById('registerForm');
    if (!registerForm) return;

    registerForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const username = document.getElementById('registerName').value.trim();
        const email = document.getElementById('registerEmail').value.trim();
        const password = document.getElementById('registerPassword').value;

        setMessage('Creating account...');

        try {
            const data = await requestJson('/api/register', {
                method: 'POST',
                body: JSON.stringify({ username, email, password })
            });

            setMessage('Account created. Redirecting to login...', 'success');
            registerForm.reset();
            setTimeout(() => {
                window.location.replace('login.html');
            }, 800);
        } catch (error) {
            setMessage(error.message, 'error');
        }
    });
}

// ---------------------------
// Forgot password form
// ---------------------------
function bindForgotPasswordForm() {
    const forgotForm = document.getElementById('forgotPasswordForm');
    if (!forgotForm) return;

    forgotForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const email = document.getElementById('forgotEmail').value.trim();
        setMessage('Generating reset link...');

        try {
            const data = await requestJson('/api/forgot-password', {
                method: 'POST',
                body: JSON.stringify({ email })
            });

            let message = data.message || 'Reset request completed';
            if (data.reset_link) {
                message += ` Use this link: ${window.location.origin}${data.reset_link}`;
            }
            setMessage(message, 'success');
        } catch (error) {
            setMessage(error.message, 'error');
        }
    });
}

// ---------------------------
// Reset password form
// ---------------------------
function bindResetPasswordForm() {
    const resetForm = document.getElementById('resetPasswordForm');
    if (!resetForm) return;

    const { uid, token } = getResetParams();
    if (!uid || !token) {
        setMessage('Invalid reset link. Please request a new one.', 'error');
        return;
    }

    resetForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const newPassword = document.getElementById('resetPassword').value;
        const confirmPassword = document.getElementById('resetPasswordConfirm').value;

        if (newPassword !== confirmPassword) {
            setMessage('Passwords do not match', 'error');
            return;
        }

        setMessage('Resetting password...');

        try {
            const data = await requestJson('/api/reset-password', {
                method: 'POST',
                body: JSON.stringify({ uid, token, new_password: newPassword })
            });

            setMessage(data.message || 'Password reset successful', 'success');
            setTimeout(() => {
                window.location.replace('/login.html');
            }, 900);
        } catch (error) {
            setMessage(error.message, 'error');
        }
    });
}

// ---------------------------
// Logout button
// ---------------------------
function bindLogoutButton() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (!logoutBtn) return;

    logoutBtn.addEventListener('click', async () => {
        try {
            const data = await requestJson('/api/logout', { method: 'POST' });
            clearSession();
            alert(data.message);
            window.location.replace('login.html');
        } catch (error) {
            alert(error.message);
        }
    });
}

// ---------------------------
// Auto redirect if already logged in
// ---------------------------
async function redirectIfLoggedIn() {
    // Keep login/register pages accessible even when a valid session exists.
    // This avoids forcing users straight to the chessboard.
    return;
}

// ---------------------------
// Initialize bindings
// ---------------------------
redirectIfLoggedIn();
bindLoginForm();
bindRegisterForm();
bindForgotPasswordForm();
bindResetPasswordForm();
bindLogoutButton();