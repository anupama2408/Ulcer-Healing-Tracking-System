// Authentication utilities

function checkAuth() {
    const token = localStorage.getItem('token');
    
    if (!token) {
        window. location.href = 'login.html';
        return false;
    }
    
    return true;
}

function getAuthHeader() {
    const token = localStorage.getItem('token');
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = 'index.html';
}
