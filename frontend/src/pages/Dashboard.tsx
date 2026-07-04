import { useQuery } from '@tanstack/react-query';
import { Server, Layers, GitBranch, Activity, Database, Users } from 'lucide-react';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';
import { useClusterStatsSocket } from '../hooks/useClusterStatsSocket';

export function Dashboard() {
  const { data: summary } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: api.dashboardSummary,
    refetchInterval: 3000,
  });
  const { history, connected } = useClusterStatsSocket();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Cluster Overview</h1>
          <p className="text-sm text-text-secondary mt-1">
            Live snapshot of brokers, topics, and consumer lag across the cluster.
          </p>
        </div>
        <span
          className={`text-xs font-medium px-2 py-1 rounded-full ${
            connected ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'
          }`}
        >
          {connected ? 'Live' : 'Disconnected'}
        </span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard
          label="Active Brokers"
          value={summary ? `${summary.active_brokers}/${summary.total_brokers}` : '—'}
          icon={Server}
          tone="success"
        />
        <StatCard label="Topics" value={summary?.topics ?? '—'} icon={Layers} />
        <StatCard label="Partitions" value={summary?.partitions ?? '—'} icon={GitBranch} />
        <StatCard label="Messages" value={summary?.message_count ?? '—'} icon={Database} />
        <StatCard
          label="Consumer Lag"
          value={summary?.consumer_lag ?? '—'}
          icon={Users}
          tone={summary && summary.consumer_lag > 0 ? 'warning' : 'default'}
        />
        <StatCard label="Throughput" value={history.length >= 2 ? 'live' : '—'} icon={Activity} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="text-sm font-medium mb-3">Messages Over Time</h2>
          {history.length > 1 ? (
            <ResponsiveContainer width="100%" height={192}>
              <LineChart data={history}>
                <XAxis dataKey="time" hide />
                <YAxis width={32} tick={{ fontSize: 11 }} stroke="#68736D" />
                <Tooltip
                  contentStyle={{ background: '#FFFFFF', border: '1px solid #E6ECE8', borderRadius: 8 }}
                />
                <Line
                  type="monotone"
                  dataKey="message_count"
                  stroke="#63C5A5"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-text-secondary text-sm">
              Waiting for live samples over the WebSocket feed...
            </div>
          )}
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="text-sm font-medium mb-3">Active Brokers Over Time</h2>
          {history.length > 1 ? (
            <ResponsiveContainer width="100%" height={192}>
              <LineChart data={history}>
                <XAxis dataKey="time" hide />
                <YAxis width={32} tick={{ fontSize: 11 }} stroke="#68736D" allowDecimals={false} />
                <Tooltip
                  contentStyle={{ background: '#FFFFFF', border: '1px solid #E6ECE8', borderRadius: 8 }}
                />
                <Line
                  type="stepAfter"
                  dataKey="active_brokers"
                  stroke="#48B07A"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-text-secondary text-sm">
              No replication activity recorded yet.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
