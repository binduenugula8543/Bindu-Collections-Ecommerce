
import { useState } from 'react'
import api from '../services/api'

function AdminLogin({ onLoginSuccess, onCancel }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleLogin = async (event) => {
    event.preventDefault()

    try {
      setLoading(true)
      setError('')

      const formData = new URLSearchParams()
      formData.append('username', username)
      formData.append('password', password)

      const response = await api.post(
        '/auth/login',
        formData,
        {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        }
      )

      const token = response.data.access_token

      sessionStorage.setItem('admin_token', token)

      onLoginSuccess()

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Login failed. Please check your credentials.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="admin-login-container">

      <style>{`
        .admin-login-container {
          width: 100%;
          display: flex;
          justify-content: center;
          align-items: center;
          padding: 35px 16px 50px;
          box-sizing: border-box;
        }

        .admin-login-card {
          width: 100%;
          max-width: 430px;
          background: #ffffff;
          padding: 35px;
          border-radius: 16px;
          border: 1px solid #eadfd6;
          box-shadow: 0 8px 28px rgba(80, 55, 40, 0.10);
          box-sizing: border-box;
          text-align: center;
        }

        .admin-login-card h2 {
          margin: 0 0 10px;
          color: #4d342b;
          font-size: 28px;
        }

        .admin-login-description {
          color: #78665e;
          font-size: 15px;
          margin: 0 0 28px;
        }

        .admin-login-form {
          display: flex;
          flex-direction: column;
          gap: 16px;
          width: 100%;
        }

        .admin-login-form input {
          width: 100%;
          box-sizing: border-box;
          padding: 13px 14px;
          border: 1px solid #d8c9bf;
          border-radius: 8px;
          font-size: 15px;
          outline: none;
          background: #fffdfb;
          color: #33251f;
          transition: border-color 0.2s, box-shadow 0.2s;
        }

        .admin-login-form input:focus {
          border-color: #805b4d;
          box-shadow: 0 0 0 3px rgba(128, 91, 77, 0.12);
        }

        .admin-login-submit {
          width: 100%;
          padding: 13px;
          border: none;
          border-radius: 8px;
          background: #805b4d;
          color: white;
          font-size: 16px;
          font-weight: 600;
          cursor: pointer;
          transition: background 0.2s;
        }

        .admin-login-submit:hover:not(:disabled) {
          background: #684638;
        }

        .admin-login-submit:disabled {
          opacity: 0.65;
          cursor: not-allowed;
        }

        .admin-login-cancel {
          width: 100%;
          padding: 12px;
          border: 1px solid #805b4d;
          border-radius: 8px;
          background: white;
          color: #684638;
          font-size: 15px;
          font-weight: 600;
          cursor: pointer;
          transition: background 0.2s;
        }

        .admin-login-cancel:hover:not(:disabled) {
          background: #f7eee8;
        }

        .admin-login-cancel:disabled {
          opacity: 0.65;
          cursor: not-allowed;
        }

        .admin-login-error {
          margin: 0;
          padding: 11px;
          border-radius: 7px;
          background: #fff0ef;
          color: #b42318;
          font-size: 14px;
          text-align: left;
          overflow-wrap: anywhere;
        }

        @media (max-width: 480px) {
          .admin-login-container {
            padding: 25px 14px 35px;
          }

          .admin-login-card {
            padding: 25px 20px;
          }

          .admin-login-card h2 {
            font-size: 24px;
          }
        }
      `}</style>

      <div className="admin-login-card">

        <h2>Admin Login</h2>

        <p className="admin-login-description">
          Sign in to manage Bindu Collections.
        </p>

        <form
          className="admin-login-form"
          onSubmit={handleLogin}
        >

          <input
            type="text"
            placeholder="Admin Username"
            aria-label="Admin Username"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
          />

          <input
            type="password"
            placeholder="Admin Password"
            aria-label="Admin Password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />

          {error && (
            <p className="admin-login-error" role="alert">
              {error}
            </p>
          )}

          <button
            className="admin-login-submit"
            type="submit"
            disabled={loading}
          >
            {loading ? 'Logging in...' : 'Login'}
          </button>

          <button
            className="admin-login-cancel"
            type="button"
            onClick={onCancel}
            disabled={loading}
          >
            Back to Store
          </button>

        </form>

      </div>

    </div>
  )
}

export default AdminLogin
