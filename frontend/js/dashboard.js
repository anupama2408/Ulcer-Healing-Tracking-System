// Dashboard utilities

const API_BASE = 'http://localhost:5000';

async function fetchSessions() {
    const token = localStorage.getItem('token');

    try {
        const response = await fetch(`${API_BASE}/api/sessions`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to fetch sessions');
        }

        const data = await response.json();
        return data.sessions;
    } catch (error) {
        console.error('Error fetching sessions:', error);
        return [];
    }
}

async function createSession(sessionName) {
    const token = localStorage.getItem('token');

    try {
        const response = await fetch(`${API_BASE}/api/sessions`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ session_name: sessionName })
        });

        if (!response.ok) {
            throw new Error('Failed to create session');
        }

        const data = await response.json();
        return data.session;
    } catch (error) {
        console.error('Error creating session:', error);
        return null;
    }
}

async function deleteSession(sessionId) {
    const token = localStorage.getItem('token');

    try {
        const response = await fetch(`${API_BASE}/api/sessions/${sessionId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to delete session');
        }

        return true;
    } catch (error) {
        console.error('Error deleting session:', error);
        return false;
    }
}
