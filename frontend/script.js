const API_URL = 'http://127.0.0.1:8000';

const authSection = document.getElementById('auth-section');
const profileSection = document.getElementById('profile-section');
const loginBox = document.getElementById('login-box');
const registerBox = document.getElementById('register-box');
const authMessage = document.getElementById('auth-message');
const profileMessage = document.getElementById('profile-message');

function setLoading(button, isLoading) {
    if (!button) return;
    button.disabled = isLoading;
    button.dataset.originalText = button.dataset.originalText || button.textContent;
    button.textContent = isLoading ? 'Загрузка...' : button.dataset.originalText;
}

function showMessage(el, text, type = 'error') {
    el.textContent = text;
    el.className = `message ${type}`;
}

function extractErrorMessage(data, fallback) {
    if (Array.isArray(data?.detail)) {
        return data.detail.map((d) => d.msg).join(', ');
    }
    return data?.detail || fallback;
}

document.getElementById('show-register').addEventListener('click', (e) => {
    e.preventDefault();
    loginBox.classList.add('hidden');
    registerBox.classList.remove('hidden');
    authMessage.textContent = '';
});

document.getElementById('show-login').addEventListener('click', (e) => {
    e.preventDefault();
    registerBox.classList.add('hidden');
    loginBox.classList.remove('hidden');
    authMessage.textContent = '';
});

document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;

    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    setLoading(btn, true);
    try {
        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            sessionStorage.setItem('just_logged_in', 'true');
            checkAuth();
        } else {
            showMessage(authMessage, extractErrorMessage(data, 'Ошибка входа'));
        }
    } catch (error) {
        showMessage(authMessage, 'Сервер недоступен');
    } finally {
        setLoading(btn, false);
    }
});

document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const username = document.getElementById('reg-username').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;

    setLoading(btn, true);
    try {
        const response = await fetch(`${API_URL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });

        const data = await response.json();

        if (response.ok) {
            showMessage(authMessage, 'Аккаунт создан! Теперь войдите.', 'success');
            registerBox.classList.add('hidden');
            loginBox.classList.remove('hidden');
        } else {
            showMessage(authMessage, extractErrorMessage(data, 'Ошибка регистрации'));
        }
    } catch (error) {
        showMessage(authMessage, 'Сервер недоступен');
    } finally {
        setLoading(btn, false);
    }
});

async function checkAuth() {
    const token = localStorage.getItem('access_token');

    if (!token) {
        authSection.classList.remove('hidden');
        profileSection.classList.add('hidden');
        return;
    }

    try {
        const response = await fetch(`${API_URL}/users/me`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (response.ok) {
            const user = await response.json();
            authSection.classList.add('hidden');
            profileSection.classList.remove('hidden');

            if (sessionStorage.getItem('just_logged_in') === 'true') {
                showMessage(profileMessage, 'Успешный вход!', 'success');
                sessionStorage.removeItem('just_logged_in');
                setTimeout(() => profileMessage.textContent = '', 3000);
            }

            document.getElementById('prof-id').textContent = user.id;
            document.getElementById('prof-username').textContent = user.username;
            document.getElementById('prof-email').textContent = user.email;
            document.getElementById('prof-created').textContent = new Date(user.created_at).toLocaleString();

            document.getElementById('update-username').value = user.username;
        } else if (response.status === 401) {
            localStorage.removeItem('access_token');
            authSection.classList.remove('hidden');
            profileSection.classList.add('hidden');
            showMessage(authMessage, 'Сессия истекла, войдите заново');
        } else {
            localStorage.removeItem('access_token');
            authSection.classList.remove('hidden');
            profileSection.classList.add('hidden');
        }
    } catch (error) {
        console.error('Ошибка проверки токена', error);
        authSection.classList.remove('hidden');
        profileSection.classList.add('hidden');
    }
}

document.getElementById('update-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const newUsername = document.getElementById('update-username').value;
    const token = localStorage.getItem('access_token');

    setLoading(btn, true);
    try {
        const response = await fetch(`${API_URL}/users/me`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({ username: newUsername })
        });

        const data = await response.json();

        if (response.ok) {
            showMessage(profileMessage, 'Профиль успешно обновлен!', 'success');
            checkAuth();
            setTimeout(() => profileMessage.textContent = '', 3000);
        } else {
            showMessage(profileMessage, extractErrorMessage(data, 'Ошибка обновления'));
        }
    } catch (error) {
        showMessage(profileMessage, 'Сервер недоступен');
    } finally {
        setLoading(btn, false);
    }
});

document.getElementById('password-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const oldPassword = document.getElementById('old-password').value;
    const newPassword = document.getElementById('new-password').value;
    const confirmPassword = document.getElementById('confirm-password').value;
    const token = localStorage.getItem('access_token');

    if (newPassword !== confirmPassword) {
        showMessage(profileMessage, 'Новые пароли не совпадают!');
        return;
    }

    setLoading(btn, true);
    try {
        const response = await fetch(`${API_URL}/users/change-password`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                old_password: oldPassword,
                new_password: newPassword
            })
        });

        if (response.ok) {
            showMessage(profileMessage, 'Пароль успешно изменен!', 'success');
            document.getElementById('old-password').value = '';
            document.getElementById('new-password').value = '';
            document.getElementById('confirm-password').value = '';
            setTimeout(() => profileMessage.textContent = '', 3000);
        } else {
            const data = await response.json();
            showMessage(profileMessage, extractErrorMessage(data, 'Ошибка смены пароля'));
        }
    } catch (error) {
        showMessage(profileMessage, 'Сервер недоступен');
    } finally {
        setLoading(btn, false);
    }
});

document.getElementById('btn-logout').addEventListener('click', () => {
    localStorage.removeItem('access_token');
    sessionStorage.removeItem('just_logged_in');
    checkAuth();
});

checkAuth();
