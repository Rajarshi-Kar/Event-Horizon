import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutGrid,
  Server,
  Layers,
  GitBranch,
  Users,
  Repeat2,
  BarChart3,
  FileText,
  Settings,
  Search,
  Bell,
  LogOut,
} from 'lucide-react';
import { useAuth } from '../auth/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: 'Cluster', icon: LayoutGrid, end: true },
  { to: '/brokers', label: 'Brokers', icon: Server },
  { to: '/topics', label: 'Topics', icon: Layers },
  { to: '/replication', label: 'Replication', icon: GitBranch },
  { to: '/consumer-groups', label: 'Consumer Groups', icon: Users },
  { to: '/messages', label: 'Message Explorer', icon: Repeat2 },
  { to: '/metrics', label: 'Metrics', icon: BarChart3 },
  { to: '/logs', label: 'Logs', icon: FileText },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Layout() {
  const { token, role, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex h-screen bg-bg text-text">
      <aside className="w-60 shrink-0 border-r border-border bg-card flex flex-col">
        <div className="h-14 flex items-center px-5 border-b border-border">
          <span className="font-semibold tracking-tight text-[15px]">EventHorizon</span>
        </div>
        <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-0.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors duration-150 ${
                  isActive
                    ? 'bg-selection text-text font-medium'
                    : 'text-text-secondary hover:bg-hover hover:text-text'
                }`
              }
            >
              <Icon size={16} strokeWidth={2} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 shrink-0 border-b border-border bg-card flex items-center justify-between px-6">
          <div className="flex items-center gap-2 text-sm text-text-secondary">
            <span className="font-medium text-text">local-cluster</span>
            <span>&middot;</span>
            <span>3 brokers</span>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-bg-secondary border border-border text-sm text-text-secondary w-64">
              <Search size={15} />
              <span>Search...</span>
            </div>
            <Bell size={17} className="text-text-secondary" />
            {token ? (
              <button
                onClick={() => {
                  logout();
                  navigate('/login');
                }}
                className="flex items-center gap-1.5 text-xs text-text-secondary hover:text-danger transition-colors duration-150"
                title={`Signed in as ${role}`}
              >
                <div className="w-7 h-7 rounded-full bg-accent/20 flex items-center justify-center text-xs font-medium text-accent">
                  {role?.slice(0, 2).toUpperCase() ?? 'EH'}
                </div>
                <LogOut size={14} />
              </button>
            ) : (
              <button
                onClick={() => navigate('/login')}
                className="text-xs font-medium text-accent hover:underline"
              >
                Sign in
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
