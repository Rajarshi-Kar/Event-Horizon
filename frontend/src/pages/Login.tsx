import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

export function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(username, password);
      navigate('/');
    } catch {
      setError('Invalid username or password');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-bg">
      <form onSubmit={handleSubmit} className="w-80 space-y-4 rounded-xl border border-border bg-card p-6">
        <div>
          <h1 className="text-lg font-semibold">EventHorizon</h1>
          <p className="text-sm text-text-secondary">Sign in to manage the cluster</p>
        </div>
        <label className="block text-sm">
          <span className="block text-xs text-text-secondary mb-1">Username</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
          />
        </label>
        <label className="block text-sm">
          <span className="block text-xs text-text-secondary mb-1">Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
          />
        </label>
        {error && <p className="text-sm text-danger">{error}</p>}
        <button
          type="submit"
          disabled={submitting}
          className="w-full py-1.5 rounded-lg text-sm font-medium bg-accent text-white disabled:opacity-50 hover:opacity-90 transition-opacity duration-150"
        >
          Sign in
        </button>
        <p className="text-xs text-text-secondary">Seeded credentials: admin / admin</p>
      </form>
    </div>
  );
}
