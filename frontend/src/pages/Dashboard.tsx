import { useQuery } from '@tanstack/react-query';
import { Server, Layers, GitBranch, Activity, Database, Users } from 'lucide-react';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';

export function Dashboard() {
  const { data: summary } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: api.dashboardSummary,
    refetchInterval: 3000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Cluster Overview</h1>
        <p className="text-sm text-text-secondary mt-1">
          Live snapshot of brokers, topics, and consumer lag across the cluster.
        </p>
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
        <StatCard label="Throughput" value="—" icon={Activity} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="text-sm font-medium mb-3">Publish Rate</h2>
          <div className="h-48 flex items-center justify-center text-text-secondary text-sm">
            No producer traffic yet — produce a message to see live throughput.
          </div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <h2 className="text-sm font-medium mb-3">Replication Traffic</h2>
          <div className="h-48 flex items-center justify-center text-text-secondary text-sm">
            No replication activity recorded yet.
          </div>
        </div>
      </div>
    </div>
  );
}
